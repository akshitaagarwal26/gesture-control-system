import cv2
import mediapipe as mp
import math
import numpy as np
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

# Audio setup
devices = AudioUtilities.GetSpeakers()
interface = devices.Activate(
    IAudioEndpointVolume._iid_, CLSCTX_ALL, None
)
volume = cast(interface, POINTER(IAudioEndpointVolume))
vol_min, vol_max, _ = volume.GetVolumeRange()

# MediaPipe setup
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)

cap = cv2.VideoCapture(0)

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

            x1 = y1 = x2 = y2 = 0

            for id, lm in enumerate(hand_landmarks.landmark):
                cx, cy = int(lm.x * w), int(lm.y * h)

                if id == 4:
                    x1, y1 = cx, cy
                    cv2.circle(frame, (x1, y1), 10, (255, 0, 0), cv2.FILLED)

                if id == 8:
                    x2, y2 = cx, cy
                    cv2.circle(frame, (x2, y2), 10, (0, 255, 0), cv2.FILLED)

            if x1 and x2:
                cv2.line(frame, (x1, y1), (x2, y2), (0, 0, 255), 3)
                length = math.hypot(x2 - x1, y2 - y1)

                vol = np.interp(length, [20, 200], [vol_min, vol_max])
                vol_bar = np.interp(length, [20, 200], [400, 150])
                vol_percent = np.interp(length, [20, 200], [0, 100])

                volume.SetMasterVolumeLevel(vol, None)

                cv2.rectangle(frame, (50, 150), (85, 400), (255, 255, 255), 3)
                cv2.rectangle(frame, (50, int(vol_bar)), (85, 400), (255, 255, 255), cv2.FILLED)

                cv2.putText(
                    frame,
                    f'{int(vol_percent)} %',
                    (35, 430),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (255, 255, 255),
                    2
                )

    cv2.imshow("Gesture Volume Control", frame)

    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()