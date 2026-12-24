#!/usr/bin/env python3
"""Publish the ground truth as /ground_truth_path, aligned to the estimate, for RViz only.

The VINS world frame and the EuRoC world frame differ, so each second the ground-truth
positions seen so far are aligned to the estimated ones (SE(3), Umeyama/Horn).
Usage: ground_truth_path.py GROUND_TRUTH.txt
"""
import sys
import numpy as np
import rclpy
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import Odometry, Path
from rclpy.node import Node


class GroundTruth(Node):
    def __init__(self, file):
        super().__init__("ground_truth_path")
        self.gt, self.t, self.p = np.loadtxt(file)[:, :4], [], []
        self.pub = self.create_publisher(Path, "/ground_truth_path", 1)
        self.create_subscription(Odometry, "/odometry", self.on_odom, 100)
        self.count = 0

    def on_odom(self, m):
        p = m.pose.pose.position
        self.t.append(m.header.stamp.sec + m.header.stamp.nanosec * 1e-9)
        self.p.append((p.x, p.y, p.z))
        self.count += 1
        if self.count % 20 or self.count < 60:
            return
        t, est = np.array(self.t), np.array(self.p)
        ok = (t >= self.gt[0, 0]) & (t <= self.gt[-1, 0])
        if ok.sum() < 40:
            return
        g = np.stack([np.interp(t[ok], self.gt[:, 0], self.gt[:, k]) for k in (1, 2, 3)], 1)
        e = est[ok]
        u, _, vt = np.linalg.svd((e - e.mean(0)).T @ (g - g.mean(0)))
        r = u @ np.diag([1, 1, np.sign(np.linalg.det(u @ vt))]) @ vt
        path = Path()
        path.header = m.header
        for x in (g - g.mean(0)) @ r.T + e.mean(0):
            s = PoseStamped()
            s.header = m.header
            s.pose.position.x, s.pose.position.y, s.pose.position.z = map(float, x)
            path.poses.append(s)
        self.pub.publish(path)


rclpy.init()
try:
    rclpy.spin(GroundTruth(sys.argv[1]))
except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
    pass
