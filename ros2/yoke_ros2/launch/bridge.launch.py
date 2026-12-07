from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("robot_id", default_value="ros2-r1"),
        DeclareLaunchArgument("site", default_value="site-a"),
        DeclareLaunchArgument("gateway", default_value="ws://127.0.0.1:8080/ws/robot"),
        Node(
            package="yoke_ros2",
            executable="robot_bridge",
            name="yoke_robot_bridge",
            output="screen",
            arguments=[
                "--robot-id", LaunchConfiguration("robot_id"),
                "--site", LaunchConfiguration("site"),
                "--gateway", LaunchConfiguration("gateway"),
            ],
        ),
    ])
