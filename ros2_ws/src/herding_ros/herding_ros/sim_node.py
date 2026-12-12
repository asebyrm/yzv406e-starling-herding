"""ROS 2 node that steps the herding simulation and publishes it to RViz.

Topics
  /herding/markers  visualization_msgs/MarkerArray  evaders, herders, goal,
                                                     steering points
  /herding/status   std_msgs/String                 step, coverage, success

Parameters (ros2 param / launch file)
  n_herders, n_evaders, aggregation, k_d, seed, rate_hz, steps_per_tick,
  evader_k, herder_k (0 = original metric rule)
"""
import os
import sys

import rclpy
from geometry_msgs.msg import Point
from rclpy.node import Node
from std_msgs.msg import String
from visualization_msgs.msg import Marker, MarkerArray

# Make the repository's herding_sim package importable when the node runs
# from the colcon workspace (repo_root/ros2_ws/src/herding_ros/...).
# realpath follows colcon's --symlink-install links back to the source tree;
# an installed copy sits up to 7 levels below the repository root.
_here = os.path.dirname(os.path.realpath(__file__))
for up in range(1, 10):
    cand = os.path.abspath(os.path.join(_here, *([".."] * up)))
    if os.path.isdir(os.path.join(cand, "herding_sim")):
        sys.path.insert(0, cand)
        break
if os.environ.get("HERDING_SIM_PATH"):
    sys.path.insert(0, os.environ["HERDING_SIM_PATH"])

from herding_sim import Params, Simulation  # noqa: E402


class HerdingSimNode(Node):
    def __init__(self):
        super().__init__("herding_sim")
        d = self.declare_parameter
        d("n_herders", 4)
        d("n_evaders", 100)
        d("aggregation", "SAC")
        d("k_d", 1.0)
        d("seed", 0)
        d("rate_hz", 30.0)
        d("steps_per_tick", 2)
        d("evader_k", 0)
        d("herder_k", 0)
        d("frame_id", "map")
        g = lambda n: self.get_parameter(n).value  # noqa: E731

        self.p = Params(
            n_herders=g("n_herders"), n_evaders=g("n_evaders"),
            aggregation=g("aggregation"), k_d=g("k_d"), seed=g("seed"),
            evader_k=g("evader_k") or None, herder_k=g("herder_k") or None)
        self.sim = Simulation(self.p)
        self.frame = g("frame_id")
        self.steps_per_tick = g("steps_per_tick")
        self.done = False

        self.pub = self.create_publisher(MarkerArray, "herding/markers", 10)
        self.status = self.create_publisher(String, "herding/status", 10)
        self.timer = self.create_timer(1.0 / g("rate_hz"), self.tick)
        self.get_logger().info(
            f"herding sim: {self.p.n_herders} herders, {self.p.n_evaders} "
            f"evaders, rule={self.p.aggregation}, k_d={self.p.k_d}")

    # ---------------------------------------------------------------- loop
    def tick(self):
        if not self.done:
            for _ in range(self.steps_per_tick):
                self.sim.step()
                if self.sim.in_goal().all():
                    self.done = True
                    self.get_logger().info(
                        f"all evaders in goal at t = {self.sim.t * self.p.dt:.1f} s")
                    break
                if self.sim.t >= self.p.max_steps:
                    self.done = True
                    break
        self.publish()

    # ---------------------------------------------------------- markers
    def _marker(self, mid, mtype, scale, rgba, ns):
        m = Marker()
        m.header.frame_id = self.frame
        m.header.stamp = self.get_clock().now().to_msg()
        m.ns, m.id, m.type, m.action = ns, mid, mtype, Marker.ADD
        m.pose.orientation.w = 1.0
        m.scale.x = m.scale.y = m.scale.z = scale
        m.color.r, m.color.g, m.color.b, m.color.a = rgba
        return m

    @staticmethod
    def _pts(arr, z=0.0):
        return [Point(x=float(x), y=float(y), z=z) for x, y in arr]

    def publish(self):
        s = self.sim
        ma = MarkerArray()

        ev = self._marker(0, Marker.SPHERE_LIST, 0.3, (0.2, 0.7, 0.3, 1.0), "evaders")
        ev.points = self._pts(s.Y)
        ma.markers.append(ev)

        he = self._marker(1, Marker.CUBE_LIST, 0.5, (0.9, 0.3, 0.2, 1.0), "herders")
        he.points = self._pts(s.X, 0.1)
        ma.markers.append(he)

        if hasattr(s, "steering_points"):
            sp = self._marker(2, Marker.SPHERE_LIST, 0.2, (1.0, 0.6, 0.1, 0.8),
                              "steering_points")
            sp.points = self._pts(s.steering_points, 0.05)
            ma.markers.append(sp)

        goal = self._marker(3, Marker.CYLINDER, 1.0, (0.1, 0.6, 0.5, 0.25), "goal")
        goal.pose.position.x, goal.pose.position.y = map(float, s.c)
        goal.scale.x = goal.scale.y = 2 * self.p.goal_radius
        goal.scale.z = 0.02
        ma.markers.append(goal)

        self.pub.publish(ma)
        cov = float(s.in_goal().mean())
        self.status.publish(String(
            data=f"t={s.t * self.p.dt:.1f}s coverage={cov:.2f} done={self.done}"))


def main():
    rclpy.init()
    node = HerdingSimNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
