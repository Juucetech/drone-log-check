# Drone log check

Reads a drone's flight log and points out sensors that misbehaved.

![Turning speed from a real log, with problems marked](docs/sample.png)

It works on logs from PX4, free software that flies many kinds of drones. It looks for four things:

| Problem | What it means |
|---|---|
| Gap | Readings stopped arriving for a moment |
| Stuck | A sensor froze and kept repeating the same number |
| Spike | One reading jumped far away and came straight back, like a loose wire |
| Battery | A voltage no real battery could have |

On one of the PX4 team's own sample logs, it found a 3-cell battery reported as **350 volts**. A real one is about 12.

## Try it

You need Python 3.10 or newer.

```
pip install -r requirements.txt
python get_logs.py
python -m logcheck --picture logs/sample.ulg
```

## Does it work?

Nobody has listed the real faults in these logs. So the exam plants 200 fake ones at a time in real recordings and counts how many get caught.

| Planted fault | Caught |
|---|---|
| Stuck for 30 ms | 0% |
| Stuck for 60 ms or more | 100% |
| Spike 20 times the normal wobble | 62% |
| Spike 40 times the normal wobble | 97% |
| Gap of 10 ms | 0% |
| Gap of 20 ms or more | 100% |

On the untouched logs it raised 3 spike alarms and 8 gap alarms. The spikes all came while the drone was being moved, so they may be false alarms.

Run it yourself with `python -m logcheck.exam logs/*.ulg`.

## The tricky part

At first it called 117 readings in one log spikes. Most were real knocks. A knock rattles the drone for several readings in a row, but a glitch is one lone reading. Checking the neighbours cut that to 3.

## What it can't do

- **It hasn't been tested on a real flight.** The motors were off in all three logs, and only a few seconds have much movement. Flying shakes the sensors a lot more, so expect more false alarms.
- It misses two spikes close together, because each one looks like the other's neighbour.
- It can't tell when a sensor is slowly drifting.
- It only reads PX4 logs, not Betaflight ones.

## Credits

- Project by Nilay Lakhani. The code was written with Claude, an AI model made by Anthropic.
- Sample logs and the log reader come from [pyulog](https://github.com/PX4/pyulog) by the PX4 team.
