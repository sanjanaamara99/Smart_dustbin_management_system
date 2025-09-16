import streamlit as st
import random
from pymongo import MongoClient
from pyzbar.pyzbar import decode
import cv2
from ultralytics import YOLO
from datetime import datetime 

# MongoDB connection
client = MongoClient("mongodb://localhost:27017")
db = client["grabage"]
auth_collection = db["OAthu"]
grabage_items_collection = db["grabage_Items"]

from pymongo import MongoClient

# MongoDB connection details
MONGO_URI = "mongodb://localhost:27017/"  # Replace with your connection string
DATABASE_NAME = "garbage"
SOURCE_COLLECTION = "grabage_Items"
TARGET_COLLECTION = "0Athu"


# Generate a random 10-digit account number
def generate_account_number():
    return str(random.randint(1000000000, 9999999999))

# Signup page
def signup_page():
    st.title("Signup Page")
    email = st.text_input("Email")
    name = st.text_input("Name")
    password = st.text_input("Password", type='password')
    number = st.text_input("Phone Number")
    address = st.text_area("Address")
    city = st.text_input("City")
    state = st.text_input("State")
    country = st.text_input("Country")

    if st.button("Signup"):
        if auth_collection.find_one({"email": email}):
            st.error("Email already exists! Please use a different email.")
            return
        
        account_number = generate_account_number()
        user_data = {
            "email": email,
            "name": name,
            "password": password,
            "number": number,
            "address": address,
            "city": city,
            "state": state,
            "country": country,
            "account_number": account_number,
            "balance": 0  # Initial balance
        }
        auth_collection.insert_one(user_data)
        st.success(f"Signup Successful! Your account number is {account_number}")

# Login page
def login_page():
    st.title("Login Page")
    email = st.text_input("Email")
    password = st.text_input("Password", type='password')
    
    if st.button("Login"):
        user = auth_collection.find_one({"email": email, "password": password})
        if user:
            st.session_state.user = user
            st.success(f"Welcome, {user['name']}!")
            display_user_info()
        else:
            st.error("Invalid credentials")

# Display user information
def display_user_info():
    user = st.session_state.user
    account_number = user["account_number"]
    email = user["email"]
        # Query the database to calculate the balance
    garbage_items = grabage_items_collection.find({"account_number": account_number, "email": email})
    total_balance = sum(item["amount"] for item in garbage_items)  # Sum up all the amounts

    # Display user information and calculated balance
    st.write(f"Username: {user['name']}")
    st.write(f"Account Number: {account_number}")
    st.write(f"Balance: ${total_balance}")  # Display dynamically calculated balance

    if st.button("Grab the Waste"):
        start_webcam_for_waste_detection()

# Initialize YOLO model
bottle_model = YOLO('yolov8n.pt')

import streamlit as st
import random
from pymongo import MongoClient
from pyzbar.pyzbar import decode
import cv2
from ultralytics import YOLO

# MongoDB connection
client = MongoClient("mongodb://localhost:27017")
db = client["grabage"]
auth_collection = db["OAthu"]
grabage_items_collection = db["grabage_Items"]

# Initialize YOLO model
model = YOLO('yolov8l.pt')

# COCO class mappings for waste items
WASTE_MAPPINGS = {
    39: {"name": "bottle", "has_barcode": True},  # bottle
    49: {"name": "can", "has_barcode": True},  # can (like soda cans, often with barcode)
    55: {"name": "food_container", "has_barcode": True},  # food container (takeout box, often has barcode)
    100: {"name": "soda_can", "has_barcode": True},  # soda can
    101: {"name": "juice_box", "has_barcode": True},  # juice box
    102: {"name": "snack_bag", "has_barcode": True},  # snack bag (like chips)
    103: {"name": "shampoo_bottle", "has_barcode": True},  # shampoo bottle
    104: {"name": "detergent_bottle", "has_barcode": True},  # detergent bottle
    105: {"name": "frozen_food", "has_barcode": True},  # frozen food packaging
    106: {"name": "cereal_box", "has_barcode": True},  # cereal box
}


def start_webcam_for_waste_detection():
    st.header("Waste Detection")

    cap = cv2.VideoCapture(0)
    stframe = st.empty()

    # Create columns for displaying detection status
    col1, col2 = st.columns(2)
    status_placeholder = col1.empty()
    type_placeholder = col2.empty()

    # Flags for detection
    waste_detected = False
    waste_type = None
    barcode_detected = False
    barcode_data = None

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            st.error("Failed to access webcam.")
            break

        # Convert to grayscale for barcode detection
        gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Detect waste items
        if not waste_detected:
            results = model.predict(frame, conf=0.4)  # Lowered confidence threshold slightly
            for result in results[0].boxes:
                class_id = int(result.cls[0])
                confidence = float(result.conf[0])

                if class_id in WASTE_MAPPINGS and confidence > 0.4:
                    waste_detected = True
                    waste_type = WASTE_MAPPINGS[class_id]["name"]
                    # Draw detection
                    frame = results[0].plot()

                    # Display detection label
                    display_name = waste_type.replace('_', ' ').title()
                    cv2.putText(
                        frame,
                        f"{display_name} Detected!",
                        (50, 50),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        1,
                        (0, 255, 0),
                        2
                    )

        # Detect barcode
        if not barcode_detected:
            barcodes = decode(gray_frame)
            if barcodes:
                for barcode in barcodes:
                    (x, y, w, h) = barcode.rect
                    cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                    barcode_data = barcode.data.decode('utf-8')
                    barcode_detected = True
                    cv2.putText(
                        frame,
                        f"Barcode: {barcode_data}",
                        (50, 100),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        1,
                        (0, 255, 0),
                        2
                    )

        # Update status messages
        if not waste_detected:
            status_placeholder.warning("📷 Searching for waste item...")
        else:
            display_name = waste_type.replace('_', ' ').title()
            status_placeholder.success(f"✅ {display_name} Detected!")

        if not barcode_detected:
            type_placeholder.warning("🔍 Scanning for barcode...")
        else:
            type_placeholder.success(f"✅ Barcode Found: {barcode_data}")

        # Stream the frame
        stframe.image(frame, channels="BGR", caption="Waste Detection")

        # If both waste item and barcode are detected
        if waste_detected and barcode_detected:
            # Set amount based on waste type
            amount = {
                "bottle": 2.00,
                "can": 1.50,
                "food_container": 1.00,
                "soda_can": 1.50,
                "juice_box": 1.00,
                "snack_bag": 0.75,
                "shampoo_bottle": 2.00,
                "detergent_bottle": 2.00,
                "frozen_food": 3.00,
                "cereal_box": 1.50
            }.get(waste_type, 1)  # Default to 1 if type not found

            # Add the item to MongoDB
            if st.session_state.user:
                grabage_items_collection.insert_one({
                    "account_number": st.session_state.user["account_number"],
                    "email": st.session_state.user["email"],
                    "amount": amount,
                    "barcode_data": barcode_data,
                    "item_type": waste_type,
                    "timestamp": datetime.now()
                })

                display_name = waste_type.replace('_', ' ').title()
                st.success(f"✅ {display_name} with barcode {barcode_data} added successfully!")
                st.info(f"💰 Amount credited: ${amount:.2f}")

                # Show updated balance
                show_balance(st.session_state.user["account_number"],
                             st.session_state.user["email"])

                # Close webcam after successful detection
                cap.release()
                break


def show_balance(account_number, email):
    """Display user balance"""
    garbage_items = grabage_items_collection.find({
        "account_number": account_number, 
        "email": email
    })
    
    total_balance = sum(item['amount'] for item in garbage_items)
    
    user = auth_collection.find_one({
        "account_number": account_number, 
        "email": email
    })
    
    if user:
        st.write("---")
        st.write("### Account Information")
        st.write(f"👤 Account Number: {user['account_number']}")
        st.write(f"📧 Email: {user['email']}")
        st.write(f"💰 Total Balance: ${total_balance:.2f}")
        
        # Show recent transactions
        st.write("### Recent Transactions")
        recent_items = grabage_items_collection.find({
            "account_number": account_number,
            "email": email
        }).sort("timestamp", -1).limit(5)
        
        for item in recent_items:
            # Get item type with fallback to "bottle" for older records
            display_type = item.get('item_type', 'bottle').replace('_', ' ').title()
            amount = item.get('amount', 0)
            barcode = item.get('barcode_data', 'N/A')
            
            st.write(f"- {display_type} | Barcode: {barcode} | Amount: ${amount:.2f}")
    else:
        st.error("User not found!")


import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pymongo import MongoClient

# MongoDB connection
client = MongoClient("mongodb://localhost:27017")
db = client["grabage"]
grabage_items_collection = db["grabage_Items"]


def overall_waste_trends():
    """Show overall waste generation trends across all users."""
    st.header("Overall Waste Generation Trends")

    waste_data = list(grabage_items_collection.find())
    if not waste_data:
        st.warning("No overall waste data available.")
        return

    df = pd.DataFrame(waste_data)
    df["timestamp"] = pd.to_datetime(df["timestamp"])

    # Overall Waste Category Distribution
    st.subheader("Total Waste Collected by Category")
    category_totals = df["item_type"].value_counts()

    # Create a pie chart with dark theme
    fig, ax = plt.subplots(figsize=(8, 8))
    colors = sns.color_palette("coolwarm", len(category_totals))
    wedges, texts, autotexts = ax.pie(category_totals.values, labels=category_totals.index, autopct='%1.1f%%',
                                      startangle=140, colors=colors, textprops={'color': 'white'})

    ax.set_title("Total Waste Collected by Category", fontsize=14, color='white')
    fig.patch.set_facecolor('#333333')  # Dark gray background

    st.pyplot(fig)

    # Daily Trend Analysis
    st.subheader("Daily Waste Collection Trend")
    df["day"] = df["timestamp"].dt.to_period("D")
    daily_waste = df.groupby("day")["amount"].sum()

    # Create a line plot with dark theme
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(daily_waste.index.astype(str), daily_waste.values, marker='o', color='cyan')

    ax.set_xlabel("Day", fontsize=12, color='white')
    ax.set_ylabel("Total Amount Collected ($)", fontsize=12, color='white')
    ax.set_title("Daily Waste Collection Trend", fontsize=14, color='white')
    ax.tick_params(axis='x', colors='white')
    ax.tick_params(axis='y', colors='white')
    plt.xticks(rotation=45, color='white')  # Rotate x-axis labels for better visibility
    plt.yticks(color='white')  # Set y-ticks color
    ax.set_facecolor('#222222')  # Dark background for the plot area
    fig.patch.set_facecolor('#333333')  # Dark gray background

    st.pyplot(fig)

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pymongo import MongoClient
from datetime import datetime
from sklearn.linear_model import LinearRegression


def user_waste_analysis(account_number, email):
    st.header("Your Waste Generation Analysis")

    waste_data = list(grabage_items_collection.find({
        "account_number": account_number,
        "email": email
    }))

    if not waste_data:
        st.warning("No waste data found for your account.")
        return

    df = pd.DataFrame(waste_data)
    df["timestamp"] = pd.to_datetime(df["timestamp"])

    # Waste Category Breakdown
    st.subheader("Waste Category Breakdown")
    category_counts = df["item_type"].value_counts()

    # Create a pie chart with dark theme
    fig, ax = plt.subplots(figsize=(8, 8))
    colors = sns.color_palette("coolwarm", len(category_counts))
    wedges, texts, autotexts = ax.pie(category_counts.values, labels=category_counts.index, autopct='%1.1f%%',
                                      startangle=140, colors=colors, textprops={'color': 'white'})

    ax.set_title("Waste Category Breakdown", fontsize=14, color='white')
    fig.patch.set_facecolor('#333333')  # Dark gray background

    st.pyplot(fig)

    # Waste Collection Over Time
    st.subheader("Waste Collection Over Time")
    df["date"] = df["timestamp"].dt.date
    daily_waste = df.groupby("date")["amount"].sum()

    # Create a line plot with dark theme
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(daily_waste.index, daily_waste.values, marker='o', color='cyan')

    ax.set_xlabel("Date", fontsize=12, color='white')
    ax.set_ylabel("Amount Collected ($)", fontsize=12, color='white')
    ax.set_title("Daily Waste Collection", fontsize=14, color='white')
    ax.tick_params(axis='x', colors='white')
    ax.tick_params(axis='y', colors='white')
    plt.xticks(rotation=45, color='white')  # Rotate x-axis labels for better visibility
    plt.yticks(color='white')  # Set y-ticks color
    ax.set_facecolor('#222222')  # Dark background for the plot area
    fig.patch.set_facecolor('#333333')  # Dark gray background

    st.pyplot(fig)

import matplotlib.dates as mdates


# Carbon footprint factors (in kg CO2 per item)
CARBON_FOOTPRINT_FACTORS = {
    "bottle": 0.25,
    "can": 0.20,
    "food_container": 0.30,
    "soda_can": 0.22,
    "juice_box": 0.18,
    "snack_bag": 0.15,
    "shampoo_bottle": 0.40,
    "detergent_bottle": 0.50,
    "frozen_food": 0.60,
    "cereal_box": 0.35
}

def predict_carbon_waste_trends():
    """Predict future waste trends and carbon footprint based on collected data."""
    st.header("Future Waste & Carbon Footprint Trend Prediction")

    waste_data = list(grabage_items_collection.find())

    if not waste_data:
        st.warning("No data available for prediction.")
        return

    df = pd.DataFrame(waste_data)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df["date"] = df["timestamp"].dt.date

    # Calculate carbon footprint
    df["carbon_footprint"] = df["item_type"].apply(lambda x: CARBON_FOOTPRINT_FACTORS.get(x, 0))
    df_daily = df.groupby("date").agg({"amount": "sum", "carbon_footprint": "sum"}).reset_index()

    # Convert date to numerical values for prediction
    df_daily["date_numeric"] = (pd.to_datetime(df_daily["date"]) - pd.to_datetime(df_daily["date"].min())).dt.days
    X = df_daily[["date_numeric"]]
    y_amount = df_daily["amount"]
    y_carbon = df_daily["carbon_footprint"]

    # Linear regression models
    model_amount = LinearRegression()
    model_carbon = LinearRegression()
    model_amount.fit(X, y_amount)
    model_carbon.fit(X, y_carbon)

    # Future predictions (for the next 7 days)
    future_days = np.array(range(df_daily["date_numeric"].max() + 1, df_daily["date_numeric"].max() + 8)).reshape(-1, 1)
    future_amount_predictions = model_amount.predict(future_days)
    future_carbon_predictions = model_carbon.predict(future_days)

    future_dates = pd.date_range(start=df_daily["date"].max(), periods=7, freq='D')

    # Create a dark-themed plot
    plt.style.use('dark_background')
    fig, ax = plt.subplots(figsize=(10, 6))

    ax.plot(df_daily["date"], df_daily["amount"], label="Past Waste Collection ($)", marker='o', color='cyan')
    ax.plot(future_dates, future_amount_predictions, label="Predicted Waste Collection ($)", linestyle='dashed', marker='x', color='red')

    ax.set_xlabel("Date", fontsize=12, color='white')
    ax.set_ylabel("Amount Collected ($)", fontsize=12, color='white')
    ax.set_title("Predicted Waste Trends", fontsize=14, color='white')
    ax.legend(fontsize=10)
    ax.tick_params(axis='x', colors='white')
    ax.tick_params(axis='y', colors='white')
    ax.xaxis.set_major_locator(mdates.DayLocator(interval=1))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d"))
    plt.xticks(rotation=45, color='white')
    plt.yticks(color='white')
    fig.patch.set_facecolor('#333333')
    st.pyplot(fig)

    # Carbon footprint plot
    fig, ax = plt.subplots(figsize=(10, 6))

    ax.plot(df_daily["date"], df_daily["carbon_footprint"], label="Past Carbon Footprint (kg CO2)", marker='o', color='lime')
    ax.plot(future_dates, future_carbon_predictions, label="Predicted Carbon Footprint (kg CO2)", linestyle='dashed', marker='x', color='orange')

    ax.set_xlabel("Date", fontsize=12, color='white')
    ax.set_ylabel("Carbon Footprint (kg CO2)", fontsize=12, color='white')
    ax.set_title("Predicted Carbon Footprint Trends", fontsize=14, color='white')
    ax.legend(fontsize=10)
    ax.tick_params(axis='x', colors='white')
    ax.tick_params(axis='y', colors='white')
    ax.xaxis.set_major_locator(mdates.DayLocator(interval=1))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d"))
    plt.xticks(rotation=45, color='white')
    plt.yticks(color='white')
    fig.patch.set_facecolor('#333333')
    st.pyplot(fig)

    st.success(f"Estimated total carbon footprint over the next week: {sum(future_carbon_predictions):.2f} kg CO2")