import time
import pyttsx3

engine = pyttsx3.init()

def speak(text):
    engine.say(text)
    engine.runAndWait()

def monitor_log():
    last_line = ""
    last_turn = ""
    last_speak_time = 0

    while True:
        try:
            with open("telemetry.log", "r") as f:
                lines = f.readlines()
                if not lines:
                    time.sleep(0.5)
                    continue

                line = lines[-1].strip()
                if line != last_line:
                    last_line = line
                    parts = line.split()
                    speed = float(parts[0].split("=")[1])
                    steer = float(parts[1].split("=")[1])

                    now = time.time()

                    # --- Announce speed every ~5 seconds
                    if now - last_speak_time > 5:
                        speak(f"Speed {int(speed)}")
                        last_speak_time = now

                    # --- Detect turn direction
                    if steer < -0.15 and last_turn != "left" and now - last_speak_time > 2:
                        speak("Turning left")
                        last_turn = "left"
                        last_speak_time = now
                    elif steer > 0.15 and last_turn != "right" and now - last_speak_time > 2:
                        speak("Turning right")
                        last_turn = "right"
                        last_speak_time = now
                    elif -0.1 <= steer <= 0.1:
                        last_turn = "straight"

            time.sleep(0.1)

        except Exception as e:
            print("Error:", e)
            time.sleep(1)

if __name__ == "__main__":
    print("Voice assistant started")
    monitor_log()
