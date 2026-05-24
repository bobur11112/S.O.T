import streamlit as st
import cv2
from ultralytics import YOLO
import supervision as sv
import pandas as pd
from datetime import datetime
import tempfile
import yt_dlp
import time
import json

st.set_page_config(page_title="Счётчик Машин и Людей", layout="wide")
st.title("🚗👤 Счётчик машин и людей")

# ================== МОДЕЛЬ ==================
@st.cache_resource
def load_model():
    return YOLO("yolov8n.pt")   # Можно поменять на yolov8s.pt для лучшей точности

model = load_model()

# ================== НАСТРОЙКИ ==================
st.sidebar.header("⚙️ Настройки")

conf_threshold = st.sidebar.slider("Порог уверенности", 0.3, 0.95, 0.5)
count_cars = st.sidebar.checkbox("Считать машины и транспорт", value=True)
count_people = st.sidebar.checkbox("Считать людей", value=True)

# Вкладка статистики
if st.sidebar.checkbox("Показывать статистику"):
    st.sidebar.subheader("📊 Статистика")
    if "total_cars" in st.session_state:
        st.sidebar.metric("🚗 Всего машин", st.session_state.total_cars)
    if "total_people" in st.session_state:
        st.sidebar.metric("👤 Всего людей", st.session_state.total_people)

# ================== ИСТОЧНИК ==================
st.header("Выберите источник")
source_type = st.radio("Источник:",
    ["📁 Видео файл", "📱 Камера телефона", "📹 Веб-камера", "🌐 IP-камера"],
    horizontal=True)

video_path = None
ip_url = None

if source_type == "📁 Видео файл":
    uploaded = st.file_uploader("Загрузите видео", type=["mp4","avi","mov","mkv"])
    if uploaded:
        with tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') as t:
            t.write(uploaded.read())
            video_path = t.name
        st.success("✅ Видео загружено")

elif source_type == "📱 Камера телефона":
    st.info("🔴 Запусти IP Webcam на телефоне и вставь ссылку ниже")
    phone_url = st.text_input("Ссылка от телефона:", placeholder="http://192.168.1.100:8080/video")
    if phone_url:
        ip_url = phone_url.strip()

elif source_type == "🌐 IP-камера":
    ip_url = st.text_input("Ссылка на камеру:", placeholder="rtsp:// или http://")

# ================== ЗАПУСК ==================
if st.button("▶️ Запустить подсчёт", type="primary", use_container_width=True):

    # Выбор источника
    if source_type == "📁 Видео файл" and video_path:
        cap = cv2.VideoCapture(video_path)
    elif ip_url:
        st.info(f"🔄 Подключаемся: {ip_url}")
        cap = cv2.VideoCapture(ip_url)
    else:
        cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        st.error("❌ Не удалось подключиться к источнику")
        st.stop()

    # ================== ОБЪЕКТЫ ==================
    byte_tracker = sv.ByteTrack()
    box_annotator = sv.BoxAnnotator()
    label_annotator = sv.LabelAnnotator()

    frame_placeholder = st.empty()
    status_text = st.empty()

    col1, col2, col3 = st.columns(3)
    m_cars = col1.empty()
    m_people = col2.empty()
    m_total = col3.empty()

    seen_cars = set()
    seen_people = set()
    frame_count = 0
    start_time = time.time()

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        frame_count += 1

        # Детекция
        results = model(frame, conf=conf_threshold, verbose=False)[0]
        detections = sv.Detections.from_ultralytics(results)
        detections = byte_tracker.update_with_detections(detections)

        # Фильтрация
        car_classes = [2, 3, 5, 7]  # car, motorcycle, bus, truck
        car_detections = detections[[c in car_classes for c in detections.class_id]]
        person_detections = detections[detections.class_id == 0]

        # Подсчёт уникальных
        if count_cars and car_detections.tracker_id is not None:
            seen_cars.update(car_detections.tracker_id)
        if count_people and person_detections.tracker_id is not None:
            seen_people.update(person_detections.tracker_id)

        # Визуализация
        annotated = frame.copy()
        if count_cars:
            annotated = box_annotator.annotate(scene=annotated, detections=car_detections)
            annotated = label_annotator.annotate(annotated, car_detections)
        if count_people:
            annotated = box_annotator.annotate(scene=annotated, detections=person_detections)
            annotated = label_annotator.annotate(annotated, person_detections)

        frame_placeholder.image(annotated, channels="BGR", use_column_width=True)

        # Обновление метрик
        total_cars = len(seen_cars)
        total_people = len(seen_people)

        m_cars.metric("🚗 Машины", total_cars)
        m_people.metric("👤 Люди", total_people)
        m_total.metric("Всего объектов", total_cars + total_people)

        status_text.text(f"Кадров обработано: {frame_count} | Время: {time.time()-start_time:.1f} сек")

        # Сохраняем в session_state для боковой панели
        st.session_state.total_cars = total_cars
        st.session_state.total_people = total_people

    cap.release()

    # ================== СОХРАНЕНИЕ ==================
    st.success(f"""
    ✅ **Обработка завершена!**

    Машины: **{total_cars}**  
    Люди: **{total_people}**  
    Всего: **{total_cars + total_people}**
    """)

    # Сохранение отчёта
    summary = {"total_cars": total_cars, "total_people": total_people, "date": str(datetime.now())}
    with open("last_result.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    st.download_button("💾 Скачать отчёт",
                       data=pd.DataFrame([summary]).to_csv(index=False),
                       file_name="result.csv")