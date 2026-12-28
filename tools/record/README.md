# Record the simulation

These two programs make the videos on the pages of lessons 04 and 05. Recording is a separate
step: no lesson, no test and no CI check needs it. It needs no GPU and no display.

1. `record.py` runs the simulation of a lesson. It adds a camera and shadows to a temporary copy of
   the world and saves every camera image. It stops with an error if an image is missing.
2. `make_video.py` makes the video and a still picture from its first image. For lesson 05 it also
   draws the recorded scans, at the places that follow from the ranges and the true pose of the robot.

The frame rate counts in simulation time, so the video plays at real speed even if the computer
simulates more slowly.

## Usage

Run all of this in the root folder of the repository. First the simulation, in the
development image (about 1 minute for each lesson):

```bash
mkdir recording
docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -e ROS_DOMAIN_ID=88 -v "$PWD:/workspace" -w /workspace pai-dev:cpu bash -c "just build && source /opt/ros/jazzy/setup.bash && source ros2_ws/install/setup.bash && python3 tools/record/record.py 04 recording/04 && python3 tools/record/record.py 05 recording/05"
```

Then the videos. The two packages are not in the image, so they go into a virtual environment that
you can delete afterwards. `imageio-ffmpeg` brings its own ffmpeg:

```bash
python3 -m venv recording/venv
recording/venv/bin/pip install pillow==13.0.0 imageio-ffmpeg==0.8.2
recording/venv/bin/python tools/record/make_video.py recording/04 site/src/assets/recordings/lesson-04.mp4
recording/venv/bin/python tools/record/make_video.py recording/05 site/src/assets/recordings/lesson-05.mp4
rm -r recording
```

Look at the result before you commit it. The noise of the lidar and the timing of the commands
differ a little from run to run. If you change what the robot does or where the camera is, also
change the captions and the descriptions on the pages, in English and in Vietnamese.
