from fastapi.testclient import TestClient
from main import app
import json

def test_auth():
    print("--- Starting Auth Flow Test ---")
    with TestClient(app) as client:
        mobile = "8888888888"
        
        # 1. Request OTP
        print("\n1. Requesting OTP...")
        res1 = client.post("/auth/request-otp", json={"mobile": mobile})
        print("Status:", res1.status_code)
        data1 = res1.json()
        print("Response:", data1)
        otp = data1.get("otp")
        
        if not otp:
            print("Failed to get OTP")
            return
            
        # 2. Verify OTP
        print("\n2. Verifying OTP...")
        res2 = client.post("/auth/verify-otp", json={"mobile": mobile, "otp": otp})
        print("Status:", res2.status_code)
        data2 = res2.json()
        print("Response:", data2)
        
        if res2.status_code != 200:
            print("Failed to verify OTP")
            return
            
        # 3. Register
        print("\n3. Registering...")
        res3 = client.post("/auth/register", json={
            "mobile": mobile,
            "full_name": "Test verification user",
            "password": "password123",
            "role": "farmer",
            "preferred_language": "en"
        })
        print("Status:", res3.status_code)
        print("Response:", res3.json())

if __name__ == "__main__":
    test_auth()
