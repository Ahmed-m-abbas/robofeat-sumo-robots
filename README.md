# 4 Sumo Robots, 4 Brains

The complete code from the RoboFeat video **"Program Your Own Sumo Robot | Webots Python Tutorial"**.
Robots with the same body and different brains push each other out of a ring, in the free simulator Webots, with one Python file. The last brain is yours.

## What you need
- Python 3 (tested with 3.15.3 and 3.13.3). On Windows, tick "Add python.exe to PATH".
- [Webots R2027a](https://cyberbotics.com). Tested on Windows. Internet at the first run.

## Run it
1. In Webots, make a new project with a new world. No background picture and no light are needed.
2. In the scene tree, set `WorldInfo` > `basicTimeStep` to `10`.
3. Click `Background`, press +, and add `Base nodes` > `Robot`. This empty robot is the referee.
4. Set its `supervisor` to `TRUE`.
5. Put `sumo_brains.py` in `controllers/sumo_brains/` inside your project. Keep this exact name: the fighters use the same file.
6. Set the Robot's `controller` to `sumo_brains`.
7. Save the world, press Reset, then Run.

You should see `Finished: my_brain 7, hunter 3`.

## Try this
Change the numbers at the top of the file:
- `FIGHTERS = ("hunter", "thinker")`, `MATCHES = 5`: the final of the video
- `MY_RANGE = 30`: 0 of 10
- `MY_SEARCH = 0.75`, `MATCHES = 100`, `SEED = 5`: 65 of 100 (0.5 gives 47)

Then write your own rules in `my_brain`.

## Credits
- Simulator: Webots by Cyberbotics (Apache 2.0). Robot model: ROSbot XL by Husarion, loaded from the Webots library (Apache 2.0). The model is not in this repository. We added the plough, plate and sensors.

Not made, sponsored or endorsed by Husarion or Cyberbotics.
