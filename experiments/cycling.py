"""Longitudinal cycling dynamics in SI units, with grade supplied in percent."""

import math


class CyclingModel:
	def __init__(self, rider_kg=90.7, bike_kg=11.0, drag_area=0.37, rolling=0.004):
		self.mass = rider_kg + bike_kg
		self.drag_area = drag_area
		self.rolling = rolling
		self.speed = 0.0

	def step(self, watts, grade_percent, dt):
		angle = math.atan(grade_percent / 100)
		road = self.mass * 9.81 * (math.sin(angle) + self.rolling * math.cos(angle))
		# Bound launch force and integrate independently of game frame rate.
		while dt > 0:
			seconds = min(dt, 0.05)
			drive = 0.97 * max(0, watts) / max(1.5, self.speed)
			drag = 0.5 * 1.225 * self.drag_area * self.speed ** 2
			self.speed = max(0.0, self.speed + seconds * (drive - road - drag) / self.mass)
			dt -= seconds
		return self.speed
