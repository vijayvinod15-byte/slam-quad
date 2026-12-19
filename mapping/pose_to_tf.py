#!/usr/bin/env python3
"""Tells ROS where the drone is, using the position ArduPilot works out by itself."""
import rclpy
from geometry_msgs.msg import PoseStamped, TransformStamped
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from tf2_ros import TransformBroadcaster


class PoseToTf(Node):
    def __init__(self):
        super().__init__("pose_to_tf")
        self.broadcaster = TransformBroadcaster(self)
        self.last_stamp = 0
        self.create_subscription(PoseStamped, "/ap/pose/filtered", self.on_pose, qos_profile_sensor_data)

    def on_pose(self, msg):
        now = self.get_clock().now()
        if now.nanoseconds <= self.last_stamp:
            return  # no simulator time yet, or two poses at the same moment
        self.last_stamp = now.nanoseconds
        t = TransformStamped()
        t.header.stamp = now.to_msg()
        t.header.frame_id = "odom"
        t.child_frame_id = "base_link"
        t.transform.translation.x = msg.pose.position.x
        t.transform.translation.y = msg.pose.position.y
        t.transform.translation.z = msg.pose.position.z
        t.transform.rotation = msg.pose.orientation
        self.broadcaster.sendTransform(t)


def main():
    rclpy.init()
    try:
        rclpy.spin(PoseToTf())
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass


if __name__ == "__main__":
    main()
