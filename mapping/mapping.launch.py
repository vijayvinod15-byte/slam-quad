"""Makes a map with the F450's lidar. Start Gazebo and ArduPilot first, then run:
ros2 launch ~/drone/mapping/mapping.launch.py
"""
from pathlib import Path

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

HERE = Path(__file__).resolve().parent
SIM_TIME = {"use_sim_time": True}


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("rviz", default_value="true"),
        DeclareLaunchArgument("port", default_value="2019"),
        # Listens to ArduPilot and passes its messages on to ROS 2
        Node(package="micro_ros_agent", executable="micro_ros_agent",
             arguments=["udp4", "--port", LaunchConfiguration("port")]),
        # Brings the lidar and the clock from Gazebo into ROS 2
        Node(package="ros_gz_bridge", executable="parameter_bridge", arguments=[
            "/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock",
            "/lidar@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan",
        ], remappings=[("/lidar", "/scan")]),
        # Where the drone is, and where the lidar sits on it (9 cm above the centre)
        ExecuteProcess(cmd=["python3", str(HERE / "pose_to_tf.py"), "--ros-args", "-p", "use_sim_time:=true"]),
        Node(package="tf2_ros", executable="static_transform_publisher",
             arguments=["--z", "0.09", "--frame-id", "base_link", "--child-frame-id", "lidar"]),
        # The map maker
        Node(package="slam_toolbox", executable="async_slam_toolbox_node", name="slam_toolbox", output="screen",
             parameters=[SIM_TIME, {
                 "odom_frame": "odom",
                 "map_frame": "map",
                 "base_frame": "base_link",
                 "scan_topic": "/scan",
                 "mode": "mapping",
                 "resolution": 0.05,
                 "max_laser_range": 12.0,
                 "minimum_travel_distance": 0.2,
                 "minimum_travel_heading": 0.2,
                 "minimum_time_interval": 0.5,
                 "map_update_interval": 2.0,
                 "transform_timeout": 0.3,
             }]),
        Node(package="rviz2", executable="rviz2", arguments=["-d", str(HERE / "mapping.rviz")],
             parameters=[SIM_TIME], condition=IfCondition(LaunchConfiguration("rviz"))),
    ])
