import cv2
import mediapipe as mp
import math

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
    h, w, c = frame.shape
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(rgb_frame)

    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

            x1 = y1 = x2 = y2 = 0

            for id, lm in enumerate(hand_landmarks.landmark):
                cx, cy = int(lm.x * w), int(lm.y * h)

                if id == 4:   # thumb tip
                    x1, y1 = cx, cy
                    cv2.circle(frame, (x1, y1), 10, (255, 0, 0), cv2.FILLED)

                if id == 8:   # index tip
                    x2, y2 = cx, cy
                    cv2.circle(frame, (x2, y2), 10, (0, 255, 0), cv2.FILLED)

            if x1 and x2:
                cv2.line(frame, (x1, y1), (x2, y2), (0, 0, 255), 3)
                length = math.hypot(x2 - x1, y2 - y1)

                cv2.putText(
                    frame,
                    f"Distance: {int(length)}",
                    (20, 50),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1,
                    (255, 255, 255),
                    2
                )

    cv2.imshow("Finger Distance", frame)

    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()