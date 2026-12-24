#!/usr/bin/env python3
"""Log /odometry to a TUM file, and the image-to-odometry latency of every estimate.

Usage: record_odometry.py OUT_DIR   (stops on SIGINT/SIGTERM)
"""
import json, os, signal, sys, time
import numpy as np
import rclpy
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data, QoSProfile
from sensor_msgs.msg import Image


class Recorder(Node):
    def __init__(self, out):
        super().__init__("odometry_recorder")
        self.f = open(os.path.join(out, "estimate.tum"), "w")
        self.seen, self.latency, self.images, self.poses, self.last = {}, [], 0, 0, None
        self.create_subscription(Image, "/cam0/image_raw", self.on_image, qos_profile_sensor_data)
        self.create_subscription(Odometry, "/odometry", self.on_odom, QoSProfile(depth=1000))

    def on_image(self, m):
        self.images += 1
        self.seen[round(m.header.stamp.sec * 1e3 + m.header.stamp.nanosec * 1e-6)] = time.monotonic()

    def on_odom(self, m):
        s, p, q = m.header.stamp, m.pose.pose.position, m.pose.pose.orientation
        stamp = f"{s.sec}.{s.nanosec:09d}"
        if stamp == self.last:
            return
        self.last = stamp
        self.poses += 1
        self.f.write(f"{stamp} {p.x:.9f} {p.y:.9f} {p.z:.9f} {q.x:.9f} {q.y:.9f} {q.z:.9f} {q.w:.9f}\n")
        t0 = self.seen.get(round(s.sec * 1e3 + s.nanosec * 1e-6))
        if t0:
            self.latency.append((time.monotonic() - t0) * 1e3)


def main():
    out = sys.argv[1]
    rclpy.init(signal_handler_options=rclpy.signals.SignalHandlerOptions.NO)
    node, stop = Recorder(out), []
    for s in (signal.SIGINT, signal.SIGTERM):
        signal.signal(s, lambda *_: stop.append(1))
    while not stop:
        rclpy.spin_once(node, timeout_sec=0.2)
    node.f.close()
    a = np.array(node.latency or [np.nan])
    json.dump({"images_received": node.images, "poses": node.poses,
               "latency_ms_mean": float(a.mean()), "latency_ms_median": float(np.median(a)),
               "latency_ms_p95": float(np.percentile(a, 95))},
              open(os.path.join(out, "runtime.json"), "w"), indent=2)


main()
