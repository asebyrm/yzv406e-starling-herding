"""Two-wheeled robots for the Gazebo test: no ROS or Gazebo imports here.

The herding model gives every agent a desired velocity vector. `to_twist`
turns it into the forward and turning speed of a differential-drive robot,
`RobotHerding` runs the model on measured robot poses, and `world_sdf` writes
the Gazebo world.
"""
import numpy as np

import herding_ros.paths  # noqa: F401  (puts herding_sim on sys.path)
from herding_sim import Simulation

# Our choices (the point-mass model has no body).
BODY_RADIUS = 0.10       # [m]
WHEEL_RADIUS = 0.04      # [m]
WHEEL_SEPARATION = 0.17  # [m]
K_TURN = 5.0             # [1/s] heading error -> turning speed
W_MAX = 6.0              # [rad/s]
MAX_ACC = 4.0            # [m/s^2]
MAX_TURN_ACC = 40.0      # [rad/s^2]
MIN_START_GAP = 0.30     # [m] between evader centres at the start
PEN_MARGIN = 0.10        # [m] entered evaders are held this far inside the goal


def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def to_twist(U, theta, k_turn=K_TURN, w_max=W_MAX):
    """Desired velocities U (n, 2) and headings (n,) -> (v, w), each (n,).

    v = |u| max(0, cos e),  w = k_turn * e,  e = heading error.
    The robot turns towards u and drives only the part of u that lies along
    its heading; it does not reverse."""
    U = np.asarray(U, float)
    speed = np.linalg.norm(U, axis=1)
    e = np.where(speed > 1e-6, wrap(np.arctan2(U[:, 1], U[:, 0]) - theta), 0.0)
    return speed * np.maximum(0.0, np.cos(e)), np.clip(k_turn * e, -w_max, w_max)


def spaced_start(params, gap=MIN_START_GAP):
    """A Simulation whose evaders start at least `gap` apart in the paper's
    start square, since robots with a body cannot overlap."""
    sim = Simulation(params)
    p = params
    rng = np.random.default_rng(p.seed)
    centre = sim.c + np.array([p.init_distance, 0.0])
    pts = []
    for _ in range(100_000):
        q = centre + rng.uniform(-p.init_square / 2, p.init_square / 2, 2)
        if all(np.linalg.norm(q - o) >= gap for o in pts):
            pts.append(q)
            if len(pts) == p.n_evaders:
                sim.Y = np.array(pts)
                return sim
    raise ValueError("start square too small for this many evaders and gap")


class RobotHerding:
    """The herding model on robot poses: evaders first, then herders."""

    def __init__(self, params):
        self.sim = spaced_start(params)
        self.xy0 = np.vstack([self.sim.Y, self.sim.X])
        self.p = params
        self.n = params.n_evaders

    def start_poses(self):
        """(n + m, 3) array of x, y and a random heading (from the seed)."""
        xy = self.xy0
        yaw = np.random.default_rng([self.p.seed or 0, 1]).uniform(-np.pi, np.pi, len(xy))
        return np.column_stack([xy, yaw])

    def _pen(self, P, U, limit, inside):
        """Cut the velocities that would cross the goal border in one step
        (the goal pen of Simulation._goal_wall, as a velocity limit)."""
        Q = P + self.p.dt * U - self.sim.c
        d = np.linalg.norm(Q, axis=1)
        bad = (d > limit) if inside else (d < limit)
        U = U.copy()
        U[bad] = (self.sim.c + Q[bad] * (limit / np.maximum(d[bad], 1e-9))[:, None]
                  - P[bad]) / self.p.dt
        return U

    def control(self, poses):
        """Measured poses (n + m, 3) -> forward and turning speeds."""
        s, p, n = self.sim, self.p, self.n
        s.Y, s.X = poses[:n, :2].copy(), poses[n:, :2].copy()
        s.entered |= np.linalg.norm(s.Y - s.c, axis=1) <= p.goal_radius
        Vy, Vx = s.evader_velocity(), s.herder_velocity()
        s.Vy, s.Vx = Vy, Vx          # alignment uses the last commanded velocity
        if p.goal_wall:
            e = s.entered
            Vy = Vy.copy()
            Vy[e] = self._pen(s.Y[e], Vy[e], p.goal_radius - PEN_MARGIN, True)
            Vx = self._pen(s.X, Vx, p.goal_radius, False)
        U = np.vstack([Vy, Vx])
        vmax = np.r_[np.full(n, p.v_e_max), np.full(len(Vx), p.v_h_max)]
        speed = np.linalg.norm(U, axis=1)
        U *= np.minimum(1.0, vmax / np.maximum(speed, 1e-9))[:, None]
        return to_twist(U, poses[:, 2])

    def lost(self):
        """(evaders outside the goal, those of them that no herder can see)."""
        s = self.sim
        outside = ~s.in_goal()
        d = np.linalg.norm(s.Y[:, None] - s.X[None], axis=2).min(axis=1)
        return int(outside.sum()), int((outside & (d > s.p.R_h)).sum())


# --------------------------------------------------------------- Gazebo world
def names(n_evaders, n_herders):
    return ([f"evader_{i}" for i in range(n_evaders)]
            + [f"herder_{i}" for i in range(n_herders)])


def _robot(name, x, y, yaw, rgb, v_max):
    wheels = ""
    for side, sy in (("left", 1), ("right", -1)):
        wheels += f"""
      <link name="{side}_wheel">
        <pose>0 {sy * WHEEL_SEPARATION / 2} {WHEEL_RADIUS} -1.5707963 0 0</pose>
        <inertial><mass>0.05</mass><inertia><ixx>3e-5</ixx><iyy>3e-5</iyy><izz>4e-5</izz></inertia></inertial>
        <collision name="c"><geometry><sphere><radius>{WHEEL_RADIUS}</radius></sphere></geometry>
          <surface><friction><ode><mu>1.0</mu><mu2>1.0</mu2></ode></friction></surface></collision>
        <visual name="v"><geometry><cylinder><radius>{WHEEL_RADIUS}</radius><length>0.02</length></cylinder></geometry>
          <material><ambient>0.1 0.1 0.1 1</ambient><diffuse>0.1 0.1 0.1 1</diffuse></material></visual>
      </link>
      <joint name="{side}_joint" type="revolute">
        <parent>base</parent><child>{side}_wheel</child>
        <axis><xyz>0 0 1</xyz><limit><lower>-1e16</lower><upper>1e16</upper></limit></axis>
      </joint>"""
    casters = "".join(f"""
        <collision name="caster_{k}"><pose>{cx} 0 {0.015} 0 0 0</pose>
          <geometry><sphere><radius>0.015</radius></sphere></geometry>
          <surface><friction><ode><mu>0</mu><mu2>0</mu2></ode></friction></surface></collision>"""
                      for k, cx in enumerate((0.075, -0.075)))
    return f"""
    <model name="{name}">
      <pose>{x:.6f} {y:.6f} 0 0 0 {yaw:.6f}</pose>
      <link name="base">
        <inertial><pose>0 0 0.04 0 0 0</pose><mass>1.0</mass>
          <inertia><ixx>0.004</ixx><iyy>0.004</iyy><izz>0.005</izz></inertia></inertial>
        <collision name="body"><pose>0 0 0.07 0 0 0</pose>
          <geometry><cylinder><radius>{BODY_RADIUS}</radius><length>0.08</length></cylinder></geometry>
          <surface><friction><ode><mu>0.1</mu><mu2>0.1</mu2></ode></friction></surface></collision>{casters}
        <visual name="body"><pose>0 0 0.07 0 0 0</pose>
          <geometry><cylinder><radius>{BODY_RADIUS}</radius><length>0.08</length></cylinder></geometry>
          <material><ambient>{rgb} 1</ambient><diffuse>{rgb} 1</diffuse></material></visual>
        <visual name="nose"><pose>0.06 0 0.115 0 0 0</pose>
          <geometry><box><size>0.06 0.03 0.01</size></box></geometry>
          <material><ambient>1 1 1 1</ambient><diffuse>1 1 1 1</diffuse></material></visual>
      </link>{wheels}
      <plugin filename="gz-sim-diff-drive-system" name="gz::sim::systems::DiffDrive">
        <left_joint>left_joint</left_joint><right_joint>right_joint</right_joint>
        <wheel_separation>{WHEEL_SEPARATION}</wheel_separation><wheel_radius>{WHEEL_RADIUS}</wheel_radius>
        <topic>/{name}/cmd_vel</topic><odom_publish_frequency>1</odom_publish_frequency>
        <max_linear_velocity>{v_max}</max_linear_velocity><min_linear_velocity>-{v_max}</min_linear_velocity>
        <max_linear_acceleration>{MAX_ACC}</max_linear_acceleration><min_linear_acceleration>-{MAX_ACC}</min_linear_acceleration>
        <max_angular_velocity>{W_MAX}</max_angular_velocity><min_angular_velocity>-{W_MAX}</min_angular_velocity>
        <max_angular_acceleration>{MAX_TURN_ACC}</max_angular_acceleration><min_angular_acceleration>-{MAX_TURN_ACC}</min_angular_acceleration>
      </plugin>
    </model>"""


def world_sdf(params, rtf=1.0, camera=False):
    """Gazebo world with every robot at its start pose."""
    poses = RobotHerding(params).start_poses()
    n, m = params.n_evaders, params.n_herders
    robots = "".join(
        _robot(name, *pose, "0.15 0.65 0.3" if i < n else "0.9 0.2 0.15",
               params.v_e_max if i < n else params.v_h_max)
        for i, (name, pose) in enumerate(zip(names(n, m), poses)))
    cx, cy = params.goal_center
    sensors = cam = ""
    if camera:
        sensors = """
    <plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors">
      <render_engine>ogre2</render_engine></plugin>"""
        cam = f"""
    <model name="camera"><static>true</static>
      <pose>{cx + 5} {cy} 22 0 1.5707963 1.5707963</pose>
      <link name="link"><sensor name="top" type="camera">
        <always_on>1</always_on><update_rate>10</update_rate><topic>/camera</topic>
        <camera><horizontal_fov>0.95</horizontal_fov>
          <image><width>1280</width><height>720</height></image>
          <clip><near>0.1</near><far>60</far></clip></camera></sensor></link></model>"""
    return f"""<?xml version="1.0"?>
<sdf version="1.9">
  <world name="herding">
    <physics name="p" type="dart"><max_step_size>0.004</max_step_size>
      <real_time_factor>{rtf}</real_time_factor></physics>
    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
    <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster">
      <dynamic_pose_hertz>1000</dynamic_pose_hertz></plugin>{sensors}
    <scene><ambient>0.7 0.7 0.7 1</ambient><background>0.8 0.8 0.8 1</background><shadows>false</shadows></scene>
    <light type="directional" name="sun"><pose>0 0 10 0 0 0</pose>
      <diffuse>0.9 0.9 0.9 1</diffuse><direction>-0.3 0.2 -0.9</direction></light>
    <model name="ground"><static>true</static><link name="link">
      <collision name="c"><geometry><plane><normal>0 0 1</normal><size>100 100</size></plane></geometry>
        <surface><friction><ode><mu>1.0</mu><mu2>1.0</mu2></ode></friction></surface></collision>
      <visual name="v"><geometry><plane><normal>0 0 1</normal><size>100 100</size></plane></geometry>
        <material><ambient>0.75 0.75 0.75 1</ambient><diffuse>0.75 0.75 0.75 1</diffuse></material></visual></link></model>
    <model name="goal"><static>true</static><pose>{cx} {cy} 0.002 0 0 0</pose><link name="link">
      <visual name="v"><geometry><cylinder><radius>{params.goal_radius}</radius><length>0.002</length></cylinder></geometry>
        <material><ambient>0.45 0.75 0.85 1</ambient><diffuse>0.45 0.75 0.85 1</diffuse></material></visual></link></model>{cam}{robots}
  </world>
</sdf>
"""
