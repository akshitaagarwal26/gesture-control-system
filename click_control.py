import cv2
import mediapipe as mp
import pyautogui
import numpy as np
import math
import time

pyautogui.FAILSAFE = False

screen_w, screen_h = pyautogui.size()

mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)

cap = cv2.VideoCapture(0)

smooth_x, smooth_y = 0, 0
last_click_time = 0
click_delay = 1.2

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

            x_thumb = y_thumb = x_index = y_index = 0

            for id, lm in enumerate(hand_landmarks.landmark):
                cx, cy = int(lm.x * w), int(lm.y * h)

                if id == 4:
                    x_thumb, y_thumb = cx, cy
                    cv2.circle(frame, (cx, cy), 10, (255, 0, 0), cv2.FILLED)

                elif id == 8:
                    x_index, y_index = cx, cy
                    cv2.circle(frame, (cx, cy), 10, (0, 255, 0), cv2.FILLED)

                    screen_x = np.interp(cx, [100, w - 100], [0, screen_w])
                    screen_y = np.interp(cy, [100, h - 100], [0, screen_h])

                    smooth_x = smooth_x + (screen_x - smooth_x) / 7
                    smooth_y = smooth_y + (screen_y - smooth_y) / 7

                    pyautogui.moveTo(smooth_x, smooth_y)

            if x_thumb and x_index:
                distance = math.hypot(x_index - x_thumb, y_index - y_thumb)

                cv2.line(frame, (x_thumb, y_thumb), (x_index, y_index), (0, 0, 255), 3)
                cv2.putText(frame, f"Distance: {int(distance)}", (20, 50),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

                if distance < 30 and (time.time() - last_click_time) > click_delay:
                    pyautogui.click()
                    last_click_time = time.time()
                    cv2.putText(frame, "CLICK", (20, 90),
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

    cv2.imshow("Gesture Click Control", frame)

    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()