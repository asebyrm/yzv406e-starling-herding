from glob import glob
from setuptools import setup

package_name = "herding_ros"

setup(
    name=package_name,
    version="0.1.0",
    packages=[package_name],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/launch", glob("launch/*.py")),
        ("share/" + package_name + "/rviz", glob("rviz/*.rviz")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="YZV406E team",
    maintainer_email="todo@example.com",
    description="ROS 2 / RViz wrapper for the outmost push herding simulator",
    license="MIT",
    entry_points={"console_scripts": ["sim_node = herding_ros.sim_node:main",
        "gazebo_node = herding_ros.gazebo_node:main"]},
)
