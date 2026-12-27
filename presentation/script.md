# Speaking script for the presentation

Nine slides, about 650 words: roughly 5 minutes at a normal speaking pace (limit: 6 minutes).
The same text is stored in the speaker notes of `slides.pptx`.

## Slide 1: Title

Start at about 0:00 (43 words)

Hello, I am Abel Tezare. My assignment is combination 24: VINS-Fusion and Kimera-VIO, two methods that estimate the motion of a robot from cameras and an IMU. I replicated VINS-Fusion on the EuRoC dataset and compared it with the published results of Kimera-VIO.

## Slide 2: How a camera and an IMU estimate motion

Start at about 0:20 (93 words)

Visual-inertial odometry has four steps. First, corners are found in each image and tracked into the next one. Second, the IMU measurements between two images are integrated into one motion constraint. Third, the last ten frames are optimised together, so that predicted and observed points agree. Fourth, the oldest frame is folded into a prior. Each pose builds on the one before, so small errors add up: that is drift. The IMU gives a single camera its metric scale. The typical failure is fast rotation in poor light, where the features are lost.

## Slide 3: Two papers, one shared benchmark

Start at about 1:03 (74 words)

The two papers share the same front-end but have different goals. VINS-Fusion is a general framework: one optimiser for stereo, one camera with an IMU, or stereo with an IMU. Kimera-VIO is the odometry module of a mapping library. It adds RANSAC checks and a smoother that works on keyframes. Both report the eleven EuRoC sequences, so they can be compared. On MH_01 the papers give 0.24 metres for VINS-Fusion and 0.11 for Kimera-VIO.

## Slide 4: What I ran: VINS-Fusion on EuRoC MH_01

Start at about 1:37 (62 words)

I ran VINS-Fusion on MH_01, an 80 metre drone flight in a machine hall. I used the ROS 2 version on Jazzy, on my laptop CPU without a GPU. A script plays the bag in real time and records the estimated poses. Then evo computes the absolute trajectory error and the relative pose error over 10 metres. Each configuration ran three times.

## Slide 5: Tracks the whole flight, 6 cm above the paper

Start at about 2:06 (76 words)

Both configurations tracked the whole flight without a reset, at about 50 milliseconds per image. The error is 0.297 metres with stereo and IMU, and 0.242 with one camera and IMU. Both are 6 centimetres above the paper. But the paper's main finding is reproduced: one camera with an IMU is more accurate here than two. In the plot, the estimated path follows the ground truth, and the stereo path is about 5 percent too small.

## Slide 6: Why the gap? The port changed the frame policy

Start at about 2:41 (83 words)

Why 6 centimetres? I compared the port with the original code and found a silent change. The original gives every second image to the optimiser; the port gives nearly every image. So the ten-frame window covers half a second instead of one, with less parallax. With the original policy the stereo error drops to 0.254, close to the paper. The second cause is the evaluated interval: the first 45 seconds are a quarter of the poses but half of the squared stereo error.

## Slide 7: Challenges: symptom, diagnosis, fix

Start at about 3:19 (75 words)

These were the main challenges. The code did not compile, because Ubuntu 24.04 has Ceres 2.2, which removed a class the code uses; I ported it to the new interface. The dataset server blocked my downloads, so I used a mirror. The node did not write its output file, so I recorded the odometry topic myself. And the pose rate was twenty per second instead of ten, which led me to the frame policy finding.

## Slide 8: Extra analysis on a second sequence, V1_02

Start at about 3:54 (70 words)

For the extra analysis I used a second sequence, V1_02. Again the original frame policy brings the stereo result close to the paper: 0.113 against 0.10. With one camera, the result depends on when the system starts: between 0.094 and 0.341 metres for start times one second apart, because a single camera must first estimate the scale. And more features help, but with smaller and smaller gains and more latency.

## Slide 9: Which method is better, and what I learned

Start at about 4:26 (73 words)

To conclude: with a stereo camera and an IMU, Kimera-VIO is more accurate, on nine of eleven sequences. I think the reasons are its outlier checks, its structureless factors and its keyframes; that is my inference, because I did not run Kimera. VINS-Fusion is better when the sensor set may change. My main lesson is that a port can change an algorithm silently, so it must be compared with the original. Thank you.
