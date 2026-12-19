#!/usr/bin/env python3
"""Flies the drone with the keyboard and uses the lidar to stop before it hits anything."""
import math
import os
import select
import shutil
import sys
import termios
import time
import tty

import rclpy
from geometry_msgs.msg import PoseStamped, TwistStamped
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan

GAP = 0.30           # metres to keep between the propeller tips and any obstacle
DRONE_RADIUS = 0.36  # metres from the centre of the drone to its propeller tips
SPEED = 0.3          # metres per second
MOVE_TIME = 3.0      # seconds the drone keeps moving after a key press
KEEP_AWAY = DRONE_RADIUS + GAP + 0.03  # from the centre, with 3 cm to spare
LOWEST, HIGHEST = 0.6, 1.8  # metres above the floor, so the lidar always sees the walls
BRAKING = 0.8        # how early it slows down (smaller is earlier)

HELP = """
Take off with QGroundControl first, then click on this window.

  Arrow keys   move (right, left, up and down on the map)
  T / B        higher / lower
  K or Space   stop
  Ctrl + C     quit

The drone stops {:.0f} cm before anything the lidar sees.
"""
# direction on the map: right, up, height
KEYS = {
    "\x1b[C": (1, 0, 0), "\x1bOC": (1, 0, 0), "I": (1, 0, 0),
    "\x1b[D": (-1, 0, 0), "\x1bOD": (-1, 0, 0), "<": (-1, 0, 0),
    "\x1b[A": (0, 1, 0), "\x1bOA": (0, 1, 0), "J": (0, 1, 0),
    "\x1b[B": (0, -1, 0), "\x1bOB": (0, -1, 0), "L": (0, -1, 0),
    "t": (0, 0, 1), "T": (0, 0, 1), "b": (0, 0, -1), "B": (0, 0, -1),
}


class FlyKeyboard(Node):
    def __init__(self):
        super().__init__("fly_keyboard")
        self.pose = self.scan = None
        self.pose_time = self.scan_time = 0.0
        self.move, self.move_until = (0, 0, 0), 0.0
        self.in_control = False
        self.status = ""
        self.publisher = self.create_publisher(TwistStamped, "/ap/cmd_vel", 10)
        self.create_subscription(PoseStamped, "/ap/pose/filtered", self.on_pose, qos_profile_sensor_data)
        self.create_subscription(LaserScan, "/scan", self.on_scan, qos_profile_sensor_data)

    def on_pose(self, msg):
        self.pose, self.pose_time = msg.pose, time.monotonic()

    def on_scan(self, msg):
        self.scan, self.scan_time = msg, time.monotonic()

    def press(self, key):
        self.move = KEYS.get(key, (0, 0, 0))
        self.move_until = time.monotonic() + MOVE_TIME
        self.in_control = True

    def obstacles(self):
        """Everything the lidar sees: (distance from the drone's centre, direction x, direction y)."""
        q = self.pose.orientation
        yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        s = self.scan
        for i, distance in enumerate(s.ranges):
            if s.range_min < distance < s.range_max:
                angle = yaw + s.angle_min + i * s.angle_increment
                yield distance, math.cos(angle), math.sin(angle)

    def free_path(self, points, x, y):
        """How far the drone can fly in this direction before it is too close to something."""
        free = math.inf
        for distance, dx, dy in points:
            ahead = distance * (dx * x + dy * y)
            sideways = distance * (dx * y - dy * x)
            if ahead > 0 and abs(sideways) < KEEP_AWAY - 0.04:
                free = min(free, ahead - math.sqrt(KEEP_AWAY ** 2 - sideways ** 2))
        return max(0.0, free)

    def send(self, x=0.0, y=0.0, z=0.0):
        msg = TwistStamped()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = "map"
        msg.twist.linear.x, msg.twist.linear.y, msg.twist.linear.z = float(x), float(y), float(z)
        self.publisher.publish(msg)

    def update(self):
        now = time.monotonic()
        if now - self.pose_time > 0.6 or now - self.scan_time > 0.6:
            self.status = "Waiting for the lidar and ArduPilot. Is start-mapping.sh running?"
            if self.in_control:
                self.send()  # it cannot see, so it stops
            return
        height = self.pose.position.z
        if height < 0.4:
            self.in_control = False  # on the floor, or still taking off
            self.status = "Take off with QGroundControl first."
            return
        points = list(self.obstacles())
        gap = min((p[0] for p in points), default=math.inf) - DRONE_RADIUS
        self.status = f"Nearest obstacle: {gap * 100:.0f} cm   Height: {height:.1f} m"
        if not self.in_control:
            return  # leave QGroundControl in charge until a key is pressed

        x, y, z = self.move if now < self.move_until else (0, 0, 0)
        z *= SPEED
        if (z > 0 and height > HIGHEST) or (z < 0 and height < LOWEST):
            z = 0.0
        speed = SPEED
        if x or y:
            speed = min(SPEED, BRAKING * self.free_path(points, x, y))
            if speed < 0.1:
                self.status += "   STOPPED: obstacle ahead"
        x, y = x * speed, y * speed
        # If it has drifted too close to something, back away from it.
        if points:
            distance, dx, dy = min(points)
            too_close = KEEP_AWAY - 0.02 - distance
            if too_close > 0:
                x -= min(0.15, 1.5 * too_close) * dx
                y -= min(0.15, 1.5 * too_close) * dy
        self.send(x, y, z)


def main():
    print(HELP.format(GAP * 100))
    settings = termios.tcgetattr(sys.stdin)
    rclpy.init()
    node = FlyKeyboard()
    next_update = 0.0
    try:
        tty.setcbreak(sys.stdin.fileno())
        while rclpy.ok():
            rclpy.spin_once(node, timeout_sec=0.02)
            if select.select([sys.stdin], [], [], 0)[0]:
                text = os.read(sys.stdin.fileno(), 64).decode(errors="ignore")
                if "\x03" in text:
                    break
                node.press(text[-3:] if text[-3:] in KEYS else text[-1:])
            if time.monotonic() >= next_update:
                next_update = time.monotonic() + 0.1
                node.update()
                width = shutil.get_terminal_size().columns - 1  # keep it on one line
                print("\r\x1b[K" + node.status[:width], end="", flush=True)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, settings)
        if rclpy.ok():
            if node.in_control:
                node.send()
            rclpy.shutdown()
        print()


if __name__ == "__main__":
    main()
