"""Route-session metrics. Use elapsed seconds, watts and game metres."""
from collections import deque
import bisect
import math


RIDER_KG = 90.7
FTP_W = None


class RideStats:
	def __init__(self, points):
		self.ascent = [0.0]
		self.axis = [0.0]
		self.repeat = bool(points and points[0] == points[-1])
		for a, b in zip(points, points[1:]):
			self.axis.append(self.axis[-1]+math.dist(a[:2],b[:2]))
			self.ascent.append(self.ascent[-1] + max(0, b[2] - a[2]))
		self.reset()

	def reset(self):
		self.previous = None
		self.elapsed = self.work = self.coverage = 0.0
		self.partial = self.fourth = self.windows = 0
		self.window = deque(maxlen=30)
		self.seconds = 0.0
		self.start = self.progress = None

	def update(self, now, progress, watts):
		if progress is None:
			self.previous = None
			self.window.clear()
			self.seconds = 0.0
			self.partial = 0
			return
		if self.start is None or progress < self.progress - 10:
			self.reset()
			self.start = progress
		self.progress = progress
		if self.previous is not None:
			t, power = self.previous
			dt = now - t
			if 0 < dt <= 1.6:
				self.elapsed += dt
			if 0 < dt <= 1.6 and power is not None and watts is not None:
				self.work += power * dt
				self.coverage += dt
				# Split irregular updates into one-second energy buckets.
				while dt > 0:
					part = min(dt, 1 - self.seconds)
					self.partial += power * part
					self.seconds += part
					dt -= part
					if self.seconds >= 1:
						self.window.append(self.partial)
						self.partial = self.seconds = 0.0
						if len(self.window) == 30:
							self.fourth += (sum(self.window) / 30) ** 4
							self.windows += 1
			else:
				self.window.clear()
				self.partial = self.seconds = 0.0
		self.previous = now, watts

	def fields(self, watts):
		np = (self.fourth / self.windows) ** .25 if self.windows else None
		stress = self.coverage / 36 * (np / FTP_W) ** 2 if FTP_W and np is not None else None
		def feet(distance):
			laps = 0
			if self.repeat and self.axis[-1]:
				laps, distance = divmod(distance,self.axis[-1])
			i = min(len(self.axis)-1,bisect.bisect_left(self.axis,distance))
			return (laps*self.ascent[-1]+self.ascent[i])*3.28084
		def number(value, digits=0):
			return f"{value:.{digits}f}" if value is not None else "--"
		return [
			number(watts / RIDER_KG if watts is not None else None, 2),
			number(stress, 1),
			number(self.work / 1000 if self.coverage else None),
			number(self.work / self.coverage if self.coverage else None),
			number(np),
			number(feet(self.progress) - feet(self.start) if self.start is not None else None),
			str(int(self.elapsed)) if self.start is not None else "--",
		]
