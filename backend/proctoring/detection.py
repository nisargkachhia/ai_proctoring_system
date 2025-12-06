import cv2
import numpy as np
import base64

# Load Haar cascade as a simple face detector (placeholder)
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')


def decode_base64_image(data_uri: str):
    """
    data_uri like 'data:image/jpeg;base64,/9j/...'
    returns OpenCV BGR image
    """
    if ',' in data_uri:
        _, encoded = data_uri.split(',', 1)
    else:
        encoded = data_uri
    img_bytes = base64.b64decode(encoded)
    img_array = np.frombuffer(img_bytes, dtype=np.uint8)
    img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
    return img


def analyze_frame(data_uri: str):
    """
    Returns flags for:
    - face_missing
    - multiple_persons
    - phone_detected (dummy for now)
    """
    img = decode_base64_image(data_uri)
    if img is None:
        return {
            'face_missing': True,
            'multiple_persons': False,
            'phone_detected': False,
        }

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, 1.3, 5)

    face_count = len(faces)

    face_missing = face_count == 0
    multiple_persons = face_count > 1

    # TODO: replace with real phone detection (YOLO / SSD etc.)
    phone_detected = False

    return {
        'face_missing': face_missing,
        'multiple_persons': multiple_persons,
        'phone_detected': phone_detected,
    }
