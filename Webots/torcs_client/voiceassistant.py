import pyttsx3

class VoiceAssistant:
    def __init__(self, rate=150, volume=1.0):
        self.engine = pyttsx3.init()
        self.engine.setProperty('rate', rate)
        self.engine.setProperty('volume', volume)
        self.last_direction = ""
        self.last_speed = -1

    def announce(self, state):
        steer = float(state.get("steer", 0))
        speed = float(state.get("speedX", 0))

        # Direction
        if steer > 0.1:
            direction = "Turning right"
        elif steer < -0.1:
            direction = "Turning left"
        else:
            direction = "Going straight"

        if direction != self.last_direction:
            self.engine.say(direction)
            self.engine.runAndWait()
            self.last_direction = direction

        # Speed (announce only if significant change)
        if abs(speed - self.last_speed) > 10:
            self.engine.say(f"Speed = {int(speed)}")
            self.engine.runAndWait()
            self.last_speed = speed
