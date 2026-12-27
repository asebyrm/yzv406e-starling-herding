"""Drives the two-wheeled robots in Gazebo with the herding model.

Every `dt` = 0.1 s of simulated time the node reads all robot poses, computes
each agent's desired velocity with `Simulation.evader_velocity()` and
`herder_velocity()`, and sends it as forward and turning speed.

Subscribes  Gazebo topic /world/herding/dynamic_pose/info (gz.msgs.Pose_V), read
            directly: ros_gz_bridge drops the robot names of a Pose_V
            /camera            sensor_msgs/Image    (only with `video`)
Publishes   /<robot>/cmd_vel   geometry_msgs/Twist
            /herding/status    std_msgs/String

Parameters: n_herders, n_evaders, seed, evader_k, herder_k (0 = metric),
pen_fix (herders skip evaders in the goal and search when they see no other),
r_e, r_h, max_time, result (CSV file, one row appended), video (mp4 file).

The clock of a run starts only when a test command has reached every robot in
Gazebo; until then all robots stand still. During the run the node also listens
to the commands on the Gazebo side and records their delay in simulated time.
"""
import csv
import os
import subprocess
import threading

import numpy as np
import rclpy
from geometry_msgs.msg import Twist
from gz.msgs10.pose_v_pb2 import Pose_V
from gz.msgs10.twist_pb2 import Twist as GzTwist
from gz.transport13 import Node as GzNode
from rclpy.node import Node
from std_msgs.msg import String

from herding_ros.robots import RobotHerding, names
from herding_sim import Params, herd_spread

POSES = "/world/herding/dynamic_pose/info"

FIELDS = ["R_e", "R_h", "evader_k", "herder_k", "pen_fix", "n", "m", "seed", "success",
          "completion_time", "coverage_rate", "outside", "lost", "spread_100s",
          "control_dt_mean", "control_dt_max", "cmd_delay_mean", "cmd_delay_p99",
          "cmd_delay_max"]


def declare_params(node):
    """Declare the shared parameters and return the model's Params."""
    for name, default in (("n_herders", 5), ("n_evaders", 20), ("seed", 0),
                          ("evader_k", 0), ("herder_k", 0), ("r_e", 2.0),
                          ("r_h", 3.0), ("pen_fix", True), ("max_time", 1000.0), ("result", ""),
                          ("video", "")):
        node.declare_parameter(name, default)
    g = lambda n: node.get_parameter(n).value  # noqa: E731
    return Params(n_herders=g("n_herders"), n_evaders=g("n_evaders"),
                  seed=g("seed"), R_e=g("r_e"), R_h=g("r_h"),
                  evader_k=g("evader_k") or None, herder_k=g("herder_k") or None,
                  skip_penned=g("pen_fix"), search=g("pen_fix"),
                  max_steps=round(g("max_time") / 0.1))


class GazeboHerding(Node):
    def __init__(self):
        super().__init__("gazebo_herding")
        self.p = declare_params(self)
        self.result = self.get_parameter("result").value
        self.video = self.get_parameter("video").value
        self.ctl = RobotHerding(self.p)
        self.names = names(self.p.n_evaders, self.p.n_herders)
        self.index = {n: i for i, n in enumerate(self.names)}
        self.poses = self.ctl.start_poses()
        self.seen = np.zeros(len(self.names), bool)
        self.t = self.t0 = self.next = None
        self.ticks, self.spread, self.delays = [], [], []
        self.linked = set()             # robots that a test command has reached
        self.sent = None                # simulated time of the last command sent
        self.finished, self.ffmpeg = threading.Event(), None

        self.pubs = [self.create_publisher(Twist, f"{n}/cmd_vel", 1)
                     for n in self.names]
        self.status = self.create_publisher(String, "herding/status", 10)
        if self.video:
            from sensor_msgs.msg import Image
            self.create_subscription(Image, "camera", self.on_image, 10)
        self.get_logger().info(
            f"{self.p.n_herders} herders, {self.p.n_evaders} evaders, "
            f"R_e={self.p.R_e}, R_h={self.p.R_h}, seed={self.p.seed}")

    def start(self):
        self.gz = GzNode()
        if not self.gz.subscribe(Pose_V, POSES, self.on_poses):
            raise RuntimeError(f"cannot subscribe to {POSES}")
        self.echo = []                  # one Gazebo node per robot, see on_echo
        for name in self.names:
            node = GzNode()
            node.subscribe(GzTwist, f"/{name}/cmd_vel",
                           lambda msg, name=name: self.on_echo(name))
            self.echo.append(node)

    def on_echo(self, name):
        """A command arrived on the Gazebo side."""
        if self.t0 is None:
            self.linked.add(name)
        elif name == self.names[-1] and self.sent is not None:
            self.delays.append(self.t - self.sent)   # last robot commanded
            self.sent = None

    def on_poses(self, msg):
        """Runs in Gazebo transport's thread; the control loop lives here."""
        if self.finished.is_set():
            return
        self.t = msg.header.stamp.sec + 1e-9 * msg.header.stamp.nsec
        if self.next is not None and self.t + 1e-6 < self.next:
            return
        for pose in msg.pose:
            i = self.index.get(pose.name)
            if i is not None:
                q, r = pose.position, pose.orientation
                self.poses[i] = (q.x, q.y, np.arctan2(2 * (r.w * r.z + r.x * r.y),
                                                      1 - 2 * (r.y ** 2 + r.z ** 2)))
                self.seen[i] = True
        if not self.seen.all():
            return
        if self.t0 is None:
            if len(self.linked) < len(self.names):   # test command, 10 Hz
                for pub in self.pubs:
                    pub.publish(Twist())
                self.next = self.t + self.p.dt
                return
            self.t0 = self.next = self.t
            self.get_logger().info(f"all robots linked after {self.t:.1f} s")
            for node in self.echo[:-1]:
                node.unsubscribe(f"/{self.names[self.echo.index(node)]}/cmd_vel")
        self.next += self.p.dt
        if self.next <= self.t:                     # fell behind: no catching up
            self.next = self.t + self.p.dt
        self.tick()

    def tick(self):
        self.ticks.append(self.t)
        t = self.t - self.t0
        v, w = self.ctl.control(self.poses)
        done = bool(self.ctl.sim.in_goal().all())
        over = t >= self.p.max_steps * self.p.dt
        if done or over:
            v, w = v * 0, w * 0
        for pub, a, b in zip(self.pubs, v, w):
            m = Twist()
            m.linear.x, m.angular.z = float(a), float(b)
            pub.publish(m)
        self.sent = self.t
        if t <= 100 and len(self.ticks) % 50 == 0:
            self.spread.append(herd_spread(self.ctl.sim.Y))
        cov = float(self.ctl.sim.in_goal().mean())
        if len(self.ticks) % 10 == 1 or done or over:
            self.status.publish(String(data=f"t={t:.1f}s coverage={cov:.2f} done={done}"))
        if len(self.ticks) % 500 == 0:
            self.get_logger().info(f"t = {t:.0f} s, coverage = {cov:.2f}")
        if done or over:
            self.finish(done, t, cov)

    def finish(self, done, t, cov):
        out, lost = self.ctl.lost()
        dts = np.diff(self.ticks) if len(self.ticks) > 1 else np.array([np.nan])
        delays = self.delays or [np.nan]
        p = self.p
        row = dict(R_e=p.R_e, R_h=p.R_h, evader_k=p.evader_k or "",
                   herder_k=p.herder_k or "", pen_fix=p.skip_penned, n=p.n_evaders, m=p.n_herders,
                   seed=p.seed, success=done,
                   completion_time=round(t, 2) if done else "nan",
                   coverage_rate=cov, outside=out, lost=lost,
                   spread_100s=round(float(np.mean(self.spread)), 4) if self.spread else "nan",
                   control_dt_mean=round(float(dts.mean()), 4),
                   control_dt_max=round(float(dts.max()), 4),
                   cmd_delay_mean=round(float(np.mean(delays)), 4),
                   cmd_delay_p99=round(float(np.quantile(delays, .99)), 4),
                   cmd_delay_max=round(float(np.max(delays)), 4))
        self.get_logger().info(f"finished: {row}")
        if self.result:
            new = not os.path.exists(self.result)
            with open(self.result, "a", newline="") as f:
                w = csv.DictWriter(f, fieldnames=FIELDS)
                if new:
                    w.writeheader()
                w.writerow(row)
        self.finished.set()

    def on_image(self, msg):
        if self.ffmpeg is None:
            self.ffmpeg = subprocess.Popen(
                ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo",
                 "-pix_fmt", "rgb24", "-s", f"{msg.width}x{msg.height}", "-r", "30",
                 "-i", "-", "-pix_fmt", "yuv420p", "-crf", "26", self.video],
                stdin=subprocess.PIPE)
        self.ffmpeg.stdin.write(bytes(msg.data))


def main():
    rclpy.init()
    node = GazeboHerding()
    try:
        node.start()
        while rclpy.ok() and not node.finished.is_set():
            rclpy.spin_once(node, timeout_sec=0.1)
    except KeyboardInterrupt:
        pass
    finally:
        if node.ffmpeg:
            node.ffmpeg.stdin.close()
            node.ffmpeg.wait()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
