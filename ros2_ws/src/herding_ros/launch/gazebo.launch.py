"""Gazebo test: two-wheeled herders and evaders.

    ros2 launch herding_ros gazebo.launch.py r_e:=4.0 r_h:=6.0 seed:=0

pen_fix:=false gives the paper's herder rule, which can get stuck at the goal
border. gui:=false runs the server only. rtf is the real-time factor asked for.
video:=/abs/file.mp4 films the run with a camera above the field
(10 frames per simulated second, played back at 30 fps, i.e. 3x speed).
"""
import os
import tempfile

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, IncludeLaunchDescription,
                            OpaqueFunction, RegisterEventHandler, Shutdown)
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def boolean(s):
    return s.lower() == "true"


ARGS = {"n_herders": ("5", int), "n_evaders": ("20", int), "seed": ("0", int),
        "evader_k": ("0", int), "herder_k": ("0", int), "r_e": ("2.0", float),
        "r_h": ("3.0", float), "pen_fix": ("true", boolean),
        "max_time": ("1000.0", float),
        "result": ("", str), "video": ("", str)}


def setup(context):
    from herding_ros.robots import names, world_sdf
    from herding_sim import Params
    v = {k: t(LaunchConfiguration(k).perform(context)) for k, (_, t) in ARGS.items()}
    params = Params(n_herders=v["n_herders"], n_evaders=v["n_evaders"], seed=v["seed"],
                    R_e=v["r_e"], R_h=v["r_h"])
    rtf = float(LaunchConfiguration("rtf").perform(context))
    f = tempfile.NamedTemporaryFile("w", suffix=".sdf", prefix="herding_", delete=False)
    with f:
        f.write(world_sdf(params, rtf=rtf, camera=bool(v["video"])))

    gz = os.path.join(get_package_share_directory("ros_gz_sim"), "launch", "gz_sim.launch.py")
    gazebo = [IncludeLaunchDescription(
        PythonLaunchDescriptionSource(gz),
        launch_arguments={"gz_args": f"-r -s -v1 {f.name}",
                          "on_exit_shutdown": "true"}.items())]
    if LaunchConfiguration("gui").perform(context).lower() == "true":
        gazebo.append(IncludeLaunchDescription(
            PythonLaunchDescriptionSource(gz),
            launch_arguments={"gz_args": "-g -v1"}.items()))

    topics = [f"/{n}/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist"
              for n in names(v["n_evaders"], v["n_herders"])]
    if v["video"]:
        topics.append("/camera@sensor_msgs/msg/Image[gz.msgs.Image")
    bridge = Node(package="ros_gz_bridge", executable="parameter_bridge",
                  arguments=topics, output="log")
    node = Node(package="herding_ros", executable="gazebo_node", output="screen",
                parameters=[{k: ParameterValue(x, value_type=type(x)) for k, x in v.items()}])
    # end everything when the run is over
    stop = RegisterEventHandler(OnProcessExit(target_action=node, on_exit=[Shutdown()]))
    return gazebo + [bridge, node, stop]


def generate_launch_description():
    decl = [DeclareLaunchArgument(k, default_value=d) for k, (d, _) in ARGS.items()]
    decl += [DeclareLaunchArgument("gui", default_value="true"),
             DeclareLaunchArgument("rtf", default_value="1.0")]
    return LaunchDescription(decl + [OpaqueFunction(function=setup)])
