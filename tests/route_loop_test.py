import math
import unittest
from experiments import route_trial as trial


def ring(count=200):
	r = count * .84 / math.tau
	points = [[r*math.cos(i*math.tau/count), r*math.sin(i*math.tau/count),
		math.sin(i*math.tau/count)] for i in range(count)]
	return trial._validate_route(dict(version=1, path=points+[points[0]], loop=dict(closed=True)))


def pose(points, i):
	n = len(points)-1
	a, b = points[i%n], points[(i+1)%n]
	return trial.Pose(*a, math.atan2(b[1]-a[1], b[0]-a[0]), 6)


class Loop(unittest.TestCase):
	def test_bend(self):
		points = ring()
		self.assertTrue(trial.eligible(points))
		f = trial.Follower(points)
		f.loop_mode = True
		for i in range(620):
			before = f.total
			f.step(pose(points,i), i*.14)
			self.assertGreaterEqual(f.total,before)
			self.assertEqual(f.lap,1+max(0,i-1)//200)
		self.assertAlmostEqual(f.total,619*f.s[-1]/200)
		self.assertGreater(f.telemetry.smoothed_grade_percent,0)

	def test_overlap_and_legacy(self):
		points = ring()
		self.assertIsNotNone(trial.captured_loop(points + points[1:6]))
		self.assertIsNone(trial.captured_loop(points[:-4]))
		self.assertFalse(trial.eligible(points[:]))
		points.closed = False
		self.assertFalse(trial.eligible(points))
		points.closed = True
		# A V1-adjusted line with a smooth join cannot reveal its original gap.
		for i, point in enumerate(points[:-1]):
			point[0] += .4*math.sin(math.tau*i/200)
		self.assertTrue(trial.eligible(points))
		points[-1] = [*points[0][:2], 6]
		self.assertFalse(trial.eligible(points))
		points[-1] = points[0]
		points[-4:-1] = points[3:0:-1]
		self.assertFalse(trial.eligible(points))

	def test_crossing_and_deck(self):
		# A remote leg crosses the local window at the same XY.
		for z in (0, 8):
			points = ring()
			for j in range(-5,6):
				points[100+j] = [points[30][0]+j*.84, points[30][1], z]
			f = trial.Follower(points)
			f.loop_mode = True
			for i in range(36):
				f.step(pose(points,i),i*.14)
			self.assertEqual(f.progress,35)
			if z:
				with self.assertRaises(trial.StopTrial):
					f.project(trial.Pose(*points[100],pose(points,35).yaw,5))

	def test_gap_jitter_and_restart(self):
		points = ring()
		f = trial.Follower(points)
		f.loop_mode = True
		for i in [*range(199),201,201,202]:
			f.step(pose(points,i),i*.14)
		self.assertEqual(f.lap,2)
		self.assertFalse(f.armed)
		previous = f.total
		f.step(pose(points,202),30)
		self.assertEqual(f.total,previous)
		with self.assertRaises(trial.StopTrial):
			f.step(pose(points,210),31)
		self.assertEqual(f.lap,2)

	def test_follow_resume_and_fault(self):
		from unittest.mock import Mock, patch
		from pathlib import Path
		import tempfile
		import json
		points = ring()
		length = trial.route_totals(points)[0]
		def message(i, t, speed):
			q = pose(points,i)
			return f"resume {t} {q.x} {q.y} {q.z} {math.cos(q.yaw)} {math.sin(q.yaw)} {speed}\n"
		with tempfile.TemporaryDirectory() as folder:
			path = Path(folder)/"pose.txt"
			rows = [message(198,1,0),message(199,1.1,6),message(201,1.3,6),message(202,1.4,6),message(215,1.5,6)]
			laps = []
			with (patch.object(trial.steering_pulse,"stamp",side_effect=[0,110,130,150,170,190]),
					patch.object(trial.time,"time_ns",side_effect=[100,120,140,160,180,200]),
					patch.object(Path,"read_text",side_effect=rows)):
				trace, reason = trial.follow(points,path,lambda: True,lambda _:False,Mock(),True,
					checkpoint=length*1.99,loop_forever=True,on_lap=laps.append)
			self.assertEqual(laps[-2:],[2,3])
			self.assertGreater(trace[-1][1],2*length)
			self.assertIn("Lost",reason)
			bridge = trial.QZBridge("offline")
			bridge.enabled = True
			bridge.end_segment(reason)
			bridge.end_segment("Parked alignment | Rejected")
			self.assertFalse(bridge.enabled)
			debug = (path.parent/"loop-debug.jsonl").read_text().splitlines()
			self.assertEqual(json.loads(debug[-1])["fault_code"],reason)
			self.assertLessEqual(len(debug),65)


	def test_totals_and_height_repeat(self):
		from experiments.ride_stats import RideStats
		from experiments.ride_fit import Recorder
		points = ring()
		length, gain = trial.route_totals(points)
		stats = RideStats(points)
		stats.update(0,0,150)
		stats.update(1,length-.2,150)
		stats.update(2,length+.3,150)
		self.assertEqual(stats.start,0)
		self.assertEqual(stats.fields(150)[5],str(round(gain*3.28084)))
		recorder = Recorder(None,points)
		self.assertAlmostEqual(recorder.altitude(length*2.25),1.,places=3)

	def test_unarmed_and_wrong_way(self):
		points = ring()
		f = trial.Follower(points)
		f.loop_mode = True
		f.progress = 199
		f.started = True
		with self.assertRaisesRegex(trial.StopTrial,"Unarmed"):
			f.step(pose(points,1),1)
		q = pose(points,0)
		q.yaw += math.pi
		with self.assertRaises(trial.StopTrial):
			f.step(q,2)
		self.assertEqual(f.lap,1)

	def test_figure_eight_no_shortcut(self):
		# Uniformly resample a figure eight, placing the join away from the crossing.
		poses = []
		length = 0
		for i in range(1001):
			t = math.tau*i/1000+.9
			x, y = 44*math.sin(t), 24*math.sin(2*t)
			if poses:
				length += math.hypot(x-poses[-1]["x"],y-poses[-1]["y"])
			poses.append(dict(x=x,y=y,z=0,distance=length))
		path = trial._distance_path(poses)
		path.append(path[0])
		points = trial._validate_route(dict(version=1,path=trial._resample_path(path,spacing=.92),
			loop=dict(closed=True)))
		self.assertTrue(trial.eligible(points))
		f = trial.Follower(points)
		f.loop_mode = True
		for i in range(len(points)+8):
			f.step(pose(points,i),i*.16)
			if i == len(points)-1:
				self.assertEqual(f.lap,1)
			else:
				self.assertAlmostEqual(f.progress,i%(len(points)-1),places=5)
		self.assertEqual(f.lap,2)

	def test_wrong_deck_seam(self):
		points = ring()
		points[-1] = points[-1].copy()
		for i in range(1,21):
			points[-i][2] += (21-i)*.25
		self.assertFalse(trial.eligible(points))

	def test_parked_mode(self):
		from pathlib import Path
		import tempfile
		from unittest.mock import patch
		points = ring()
		with tempfile.TemporaryDirectory() as directory, patch.object(trial.run_trial,"loop_forever", False, create=True):
			root = Path(directory)
			for route, mode in [(points,"on"),(points[:],"off")]:
				(root/"ui-request.txt").write_text("lap_mode on\n")
				trial.process_ui_request(root,Path("mock.json"),route)
				self.assertEqual((root/"ui-lap-mode.txt").read_text().strip(),mode)
				self.assertEqual(trial.run_trial.loop_forever,mode=="on")

	def test_near_return_opposite_direction(self):
		points = ring()
		points[-4:] = [points[4],points[3],points[2],points[1]]
		self.assertLess(math.dist(points[-1],points[0]),1)
		self.assertFalse(trial.eligible(points))

	def test_back_up_across_seam(self):
		points = ring()
		f = trial.Follower(points)
		f.loop_mode = True
		for i in range(200):
			f.step(pose(points,i),i*.14)
		peak = 0
		for j, offset in enumerate([.1,-.1,.2,-.2,.3]):
			peak = max(peak,offset)
			x,y,z = f.sample(offset)
			f.step(trial.Pose(x,y,z,math.pi/2,1),30+j*.1)
			self.assertEqual(f.lap,2)
			self.assertAlmostEqual(f.total,f.s[-1]+peak,places=4)

	def test_restart_on_open_default_then_selector_returns_to_loop(self):
		from pathlib import Path
		import tempfile
		from unittest.mock import patch
		points = ring()
		with tempfile.TemporaryDirectory() as directory, patch.object(trial.run_trial, "loop_forever", False, create=True):
			root = Path(directory)
			mode = root / "ui-lap-mode.txt"
			self.assertTrue(trial.sync_lap_mode(root, points, True))
			self.assertFalse(trial.sync_lap_mode(root, points[:]))
			self.assertEqual(mode.read_text().strip(), "off")
			self.assertFalse(trial.sync_lap_mode(root, ring(210)))
			self.assertTrue(trial.sync_lap_mode(root, ring()))
			self.assertEqual(mode.read_text().strip(), "on")
			self.assertFalse(trial.sync_lap_mode(root, points, False))
			self.assertFalse(trial.sync_lap_mode(root, points))
