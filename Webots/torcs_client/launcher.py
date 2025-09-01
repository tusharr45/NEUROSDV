import time
import pyttsx3

def speak(text):
    engine = pyttsx3.init()
    engine.say(text)
    engine.runAndWait()

def monitor():
    last_speed_announcement = time.time()
    last_direction = None

    with open("telemetry.log", "r") as f:
        # Go to end of file
        f.seek(0, 2)

        while True:
            line = f.readline()
            if not line:
                time.sleep(0.2)
                continue

            # Example line: SPEED=120.5 STEER=-0.23
            if "SPEED" in line and "STEER" in line:
                parts = line.strip().split()
                speed = float(parts[0].split("=")[1])
                steer = float(parts[1].split("=")[1])

                # --- Direction ---
                if steer < -0.1 and last_direction != "left":
                    speak("Turning left")
                    last_direction = "left"
                elif steer > 0.1 and last_direction != "right":
                    speak("Turning right")
                    last_direction = "right"
                elif -0.1 <= steer <= 0.1:
                    last_direction = None  # reset when straight

                # --- Speed every 3 seconds ---
                if time.time() - last_speed_announcement > 3:
                    speak(f"Speed {int(speed)}")
                    last_speed_announcement = time.time()

if __name__ == "__main__":
    print("Voice assistant started...")
    monitor()
