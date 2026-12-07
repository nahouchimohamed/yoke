from setuptools import setup

package_name = "yoke_ros2"

setup(
    name=package_name,
    version="0.5.0",
    packages=[package_name],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/launch", ["launch/bridge.launch.py"]),
    ],
    install_requires=["setuptools", "websockets"],
    zip_safe=True,
    maintainer="Nahouchi Mohamed",
    maintainer_email="nahouchimohamed0@gmail.com",
    description="Optional ROS 2 robot bridge for Yoke",
    license="MIT",
    entry_points={
        "console_scripts": [
            "robot_bridge = yoke_ros2.robot_bridge:main",
        ],
    },
)
