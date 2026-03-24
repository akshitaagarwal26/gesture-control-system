import cv2
import mediapipe as mp
import pyautogui
import math
import numpy as np
import time
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

pyautogui.FAILSAFE = False

# -------------------- AUDIO SETUP --------------------
devices = AudioUtilities.GetSpeakers()
interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
volume = cast(interface, POINTER(IAudioEndpointVolume))
vol_min, vol_max, _ = volume.GetVolumeRange()

# -------------------- HAND SETUP --------------------
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)

# -------------------- SCREEN SETUP --------------------
screen_w, screen_h = pyautogui.size()

# -------------------- CAMERA --------------------
cap = cv2.VideoCapture(0)

# -------------------- VARIABLES --------------------
smooth_x, smooth_y = 0, 0
last_click_time = 0
click_delay = 1.2
last_scroll_time = 0
scroll_delay = 0.2

mode = "Inactive"
system_on = False


def fingers_up(hand_landmarks):
    landmarks = hand_landmarks.landmark
    fingers = []

    # Thumb
    if landmarks[4].x < landmarks[3].x:
        fingers.append(1)
    else:
        fingers.append(0)

    # Index
    fingers.append(1 if landmarks[8].y < landmarks[6].y else 0)

    # Middle
    fingers.append(1 if landmarks[12].y < landmarks[10].y else 0)

    # Ring
    fingers.append(1 if landmarks[16].y < landmarks[14].y else 0)

    # Pinky
    fingers.append(1 if landmarks[20].y < landmarks[18].y else 0)

    return fingers


while True:
    success, frame = cap.read()
    if not success:
        break

    frame = cv2.flip(frame, 1)
    h, w, _ = frame.shape
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(rgb_frame)

    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            landmarks = hand_landmarks.landmark

            # Landmark positions
            x_thumb = int(landmarks[4].x * w)
            y_thumb = int(landmarks[4].y * h)

            x_index = int(landmarks[8].x * w)
            y_index = int(landmarks[8].y * h)

            x_middle = int(landmarks[12].x * w)
            y_middle = int(landmarks[12].y * h)

            finger_state = fingers_up(hand_landmarks)

            # -------------------- MODE SWITCHING --------------------
            # Open palm -> Activate system
            if finger_state == [1, 1, 1, 1, 1]:
                system_on = True
                mode = "Active"

            # Thumb only -> Volume mode
            elif finger_state == [1, 0, 0, 0, 0] and system_on:
                mode = "Volume Mode"

            # Index only -> Mouse mode
            elif finger_state == [0, 1, 0, 0, 0] and system_on:
                mode = "Mouse Mode"

            # Index + Middle -> Scroll mode
            elif finger_state == [0, 1, 1, 0, 0] and system_on:
                mode = "Scroll Mode"

            # -------------------- ACTIONS --------------------
            if system_on:

                # Mouse Mode
                if mode == "Mouse Mode":
                    cv2.circle(frame, (x_index, y_index), 10, (0, 255, 0), cv2.FILLED)

                    screen_x = np.interp(x_index, [100, w - 100], [0, screen_w])
                    screen_y = np.interp(y_index, [100, h - 100], [0, screen_h])

                    smooth_x = smooth_x + (screen_x - smooth_x) / 7
                    smooth_y = smooth_y + (screen_y - smooth_y) / 7

                    pyautogui.moveTo(smooth_x, smooth_y)

                    # Click with pinch in mouse mode
                    pinch_distance = math.hypot(x_index - x_thumb, y_index - y_thumb)
                    cv2.line(frame, (x_thumb, y_thumb), (x_index, y_index), (0, 0, 255), 3)

                    if pinch_distance < 30 and (time.time() - last_click_time) > click_delay:
                        pyautogui.click()
                        last_click_time = time.time()
                        cv2.putText(frame, "CLICK", (20, 180),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)

                # Volume Mode
                elif mode == "Volume Mode":
                    cv2.circle(frame, (x_thumb, y_thumb), 10, (255, 0, 0), cv2.FILLED)
                    cv2.circle(frame, (x_index, y_index), 10, (0, 255, 0), cv2.FILLED)
                    cv2.line(frame, (x_thumb, y_thumb), (x_index, y_index), (0, 0, 255), 3)

                    length = math.hypot(x_index - x_thumb, y_index - y_thumb)

                    vol = np.interp(length, [20, 200], [vol_min, vol_max])
                    vol_bar = np.interp(length, [20, 200], [400, 150])
                    vol_percent = np.interp(length, [20, 200], [0, 100])

                    volume.SetMasterVolumeLevel(vol, None)

                    cv2.rectangle(frame, (50, 200), (85, 400), (255, 255, 255), 3)
                    cv2.rectangle(frame, (50, int(vol_bar)), (85, 400), (255, 255, 255), cv2.FILLED)
                    cv2.putText(frame, f"{int(vol_percent)} %", (30, 430),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

                # Scroll Mode
                                # Scroll Mode
                elif mode == "Scroll Mode":
                    current_time = time.time()

                    cv2.circle(frame, (x_index, y_index), 10, (0, 255, 255), cv2.FILLED)
                    cv2.circle(frame, (x_middle, y_middle), 10, (255, 0, 255), cv2.FILLED)

                    if current_time - last_scroll_time > scroll_delay:
                        center_y = (y_index + y_middle) // 2

                        cv2.line(frame, (0, h // 3), (w, h // 3), (0, 255, 0), 2)
                        cv2.line(frame, (0, 2 * h // 3), (w, 2 * h // 3), (0, 0, 255), 2)

                        if center_y < h // 3:
                            pyautogui.scroll(100)
                            last_scroll_time = current_time
                            cv2.putText(frame, "SCROLL UP", (20, 180),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)

                        elif center_y > 2 * h // 3:
                            pyautogui.scroll(-100)
                            last_scroll_time = current_time
                            cv2.putText(frame, "SCROLL DOWN", (20, 180),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)

    # -------------------- UI PANEL --------------------
    cv2.rectangle(frame, (10, 10), (360, 160), (0, 0, 0), -1)

    cv2.putText(frame, f"System: {'ON' if system_on else 'OFF'}", (20, 35),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

    cv2.putText(frame, f"Mode: {mode}", (20, 70),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

    cv2.putText(frame, "Gestures:", (20, 100),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

    cv2.putText(frame, "Palm = Start System", (20, 120),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

    cv2.putText(frame, "Thumb = Volume | 1 Finger = Mouse", (20, 140),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

    cv2.putText(frame, "2 Fingers = Scroll", (20, 155),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

    cv2.imshow("Unique Gesture Control System", frame)

    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()