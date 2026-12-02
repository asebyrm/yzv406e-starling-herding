import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    share = get_package_share_directory("herding_ros")
    args = {
        "n_herders": "4", "n_evaders": "100", "aggregation": "SAC",
        "k_d": "0.3", "seed": "0", "evader_k": "0", "herder_k": "0",
    }
    decls = [DeclareLaunchArgument(k, default_value=v) for k, v in args.items()]
    params = {k: LaunchConfiguration(k) for k in args}
    return LaunchDescription(decls + [
        Node(package="herding_ros", executable="sim_node", name="herding_sim",
             output="screen", parameters=[params]),
        Node(package="rviz2", executable="rviz2", name="rviz2",
             arguments=["-d", os.path.join(share, "rviz", "herding.rviz")]),
    ])
