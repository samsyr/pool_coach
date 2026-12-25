from random import random

import cv2

from pool_coach.billiard.collisions import contact_points


class Collisions:
    def __init__(self):
        self.collisionMarkingPoints = []

    def predict_collisions(self, billiard_inference):
        self.collisionMarkingPoints.extend(
            (x, y, 30) for x, y in contact_points(billiard_inference.balls)
        )
        return bool(self.collisionMarkingPoints)

    def draw_collision_markings(self, frame):
        for i in range(len(self.collisionMarkingPoints)):
            col = self.collisionMarkingPoints.pop(0)
            k = col[2]
            r = 255 - k * 2
            g = 30
            b = k
            x = int(col[0])
            y = int(col[1])
            if random() < 0.5:
                cv2.circle(frame, (x, y), k, (r, g, b), k)
            else:
                cv2.circle(frame, (x, y), k, (b, r, g), k)

            if col[2] > 0 and len(self.collisionMarkingPoints) < 100:
                self.collisionMarkingPoints.append((col[0], col[1], col[2] - 1))
