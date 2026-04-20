import requests
import json

BASE_URL = "http://127.0.0.1:8000"

def test_registration():
    url = f"{BASE_URL}/auth/register"
    data = {
        "full_name": "Test Farmer",
        "mobile": "9999999999",
        "password": "testpassword123",
        "role": "farmer"
    }
    print(f"Testing registration at {url}...")
    try:
        response = requests.post(url, json=data)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        return response.status_code == 200 or response.status_code == 400 # 400 if already exists
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_login():
    url = f"{BASE_URL}/auth/login"
    data = {
        "mobile": "9999999999",
        "password": "testpassword123"
    }
    print(f"\nTesting login at {url}...")
    try:
        response = requests.post(url, json=data)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        return response.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False

if __name__ == "__main__":
    if test_registration():
        test_login()
    else:
        print("Registration failed, skipping login test.")
