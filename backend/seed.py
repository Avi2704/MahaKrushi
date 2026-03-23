"""
Database Seed Script – Run once to populate all base data.
Run: python seed.py
"""
import asyncio
import json
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from sqlalchemy.ext.asyncio import AsyncSession
from database import AsyncSessionLocal, create_tables, engine, Base
from models.user import User
from models.geography import District, Taluka, Village, FarmerProfile
from core.security import hash_password
from models.infrastructure import Lab, ColdStorage
from models.equipment import Equipment
from models.data_models import MandiPrice
from core.security import hash_password
from datetime import datetime

# ── 36 Maharashtra Districts ─────────────────────────────────────────────────
DISTRICTS = [
    {"name": "Nashik", "region": "North Maharashtra", "lat": 19.9975, "lon": 73.7898},
    {"name": "Pune", "region": "Western Maharashtra", "lat": 18.5204, "lon": 73.8567},
    {"name": "Nagpur", "region": "Vidarbha", "lat": 21.1458, "lon": 79.0882},
    {"name": "Aurangabad", "region": "Marathwada", "lat": 19.8762, "lon": 75.3433},
    {"name": "Solapur", "region": "Western Maharashtra", "lat": 17.6599, "lon": 75.9064},
    {"name": "Kolhapur", "region": "Western Maharashtra", "lat": 16.7050, "lon": 74.2433},
    {"name": "Amravati", "region": "Vidarbha", "lat": 20.9320, "lon": 77.7523},
    {"name": "Nanded", "region": "Marathwada", "lat": 19.1383, "lon": 77.3210},
    {"name": "Jalgaon", "region": "North Maharashtra", "lat": 21.0077, "lon": 75.5626},
    {"name": "Ahmednagar", "region": "Western Maharashtra", "lat": 19.0948, "lon": 74.7480},
    {"name": "Satara", "region": "Western Maharashtra", "lat": 17.6805, "lon": 73.9872},
    {"name": "Sangli", "region": "Western Maharashtra", "lat": 16.8524, "lon": 74.5815},
    {"name": "Latur", "region": "Marathwada", "lat": 18.4088, "lon": 76.5604},
    {"name": "Yavatmal", "region": "Vidarbha", "lat": 20.3888, "lon": 78.1204},
    {"name": "Osmanabad", "region": "Marathwada", "lat": 18.1860, "lon": 76.0415},
    {"name": "Beed", "region": "Marathwada", "lat": 18.9890, "lon": 75.7606},
    {"name": "Parbhani", "region": "Marathwada", "lat": 19.2719, "lon": 76.7737},
    {"name": "Hingoli", "region": "Marathwada", "lat": 19.7176, "lon": 77.1490},
    {"name": "Akola", "region": "Vidarbha", "lat": 20.7002, "lon": 77.0082},
    {"name": "Buldhana", "region": "Vidarbha", "lat": 20.5292, "lon": 76.1842},
    {"name": "Washim", "region": "Vidarbha", "lat": 20.1120, "lon": 77.1467},
    {"name": "Wardha", "region": "Vidarbha", "lat": 20.7453, "lon": 78.5990},
    {"name": "Bhandara", "region": "Vidarbha", "lat": 21.1667, "lon": 79.6500},
    {"name": "Gondia", "region": "Vidarbha", "lat": 21.4613, "lon": 80.1930},
    {"name": "Chandrapur", "region": "Vidarbha", "lat": 19.9615, "lon": 79.2961},
    {"name": "Gadchiroli", "region": "Vidarbha", "lat": 20.1809, "lon": 80.0000},
    {"name": "Dhule", "region": "North Maharashtra", "lat": 20.9042, "lon": 74.7749},
    {"name": "Nandurbar", "region": "North Maharashtra", "lat": 21.3637, "lon": 74.2433},
    {"name": "Sindhudurg", "region": "Konkan", "lat": 16.3500, "lon": 73.8500},
    {"name": "Ratnagiri", "region": "Konkan", "lat": 16.9902, "lon": 73.3120},
    {"name": "Raigad", "region": "Konkan", "lat": 18.5160, "lon": 73.1800},
    {"name": "Thane", "region": "Konkan", "lat": 19.2183, "lon": 72.9781},
    {"name": "Mumbai City", "region": "Konkan", "lat": 19.0760, "lon": 72.8777},
    {"name": "Mumbai Suburban", "region": "Konkan", "lat": 19.1663, "lon": 72.8526},
    {"name": "Palghar", "region": "Konkan", "lat": 19.6967, "lon": 72.7697},
    {"name": "Kolapur", "region": "Western Maharashtra", "lat": 16.6953, "lon": 74.2332},  # alternate spelling
]

# ── Talukas (key ones per district) ─────────────────────────────────────────
TALUKAS_BY_DISTRICT = {
    "Nashik": ["Nashik", "Sinnar", "Niphad", "Dindori", "Igatpuri", "Trimbakeshwar", "Yeola", "Malegaon", "Chandwad", "Deola", "Kalwan", "Surgana", "Baglan", "Peth", "Nandgaon"],
    "Pune": ["Pune City", "Haveli", "Mulshi", "Pune Rural", "Khed", "Junnar", "Ambegaon", "Shirur", "Daund", "Indapur", "Baramati", "Purandar", "Bhor", "Velhe", "Maval"],
    "Nagpur": ["Nagpur", "Kamptee", "Hingna", "Katol", "Narkhed", "Savner", "Ramtek", "Umred", "Bhiwapur", "Kalmeshwar", "Parseoni", "Mauda", "Kuhi"],
    "Aurangabad": ["Aurangabad", "Paithan", "Gangapur", "Vaijapur", "Kannad", "Sillod", "Phulambri", "Soegaon", "Khuldabad"],
    "Kolhapur": ["Kolhapur", "Hatkanangale", "Karvir", "Kagal", "Panhala", "Shirol", "Radhanagari", "Gadhinglaj", "Chandgad", "Ajara", "Bhudargad", "Shahuwadi"],
    "Solapur": ["Solapur North", "Solapur South", "Barshi", "Pandharpur", "Akkalkot", "Mohol", "Malshiras", "Mangalvedhe", "Sangola", "Madha", "Karmala"],
    "Amravati": ["Amravati", "Nandgaon Khandeshwar", "Daryapur", "Dhamangaon", "Anjangaon Surji", "Chandur Bazar", "Warud", "Morshi", "Tiosa", "Bhatkuli", "Achalpur"],
    "Latur": ["Latur", "Udgir", "Nilanga", "Ausa", "Chakur", "Renapur", "Ahmedpur", "Deoni", "Jalkot", "Shirur Anantpal"],
    "Nashik": ["Nashik", "Sinnar", "Niphad", "Dindori", "Igatpuri", "Trimbakeshwar"],
    "Jalgaon": ["Jalgaon", "Bhusawal", "Amalner", "Pachora", "Dharangaon", "Yawal", "Erandol", "Chalisgaon", "Pachora", "Muktainagar", "Jamner"],
}

# ── Labs ─────────────────────────────────────────────────────────────────────
LABS_DATA = [
    {"name": "Maharashtra State Soil Testing Lab – Nashik", "lab_type": "Soil", "ownership": "Government", "city": "Nashik", "district": "Nashik", "phone": "0253-2577777", "lat": 19.9975, "lon": 73.7898, "services": ["Soil Nutrient", "pH Testing", "Micronutrient"], "hours": "Mon–Sat 9AM–5PM", "certification": "ICAR"},
    {"name": "MPKV Soil & Seed Testing Lab – Rahuri", "lab_type": "Both", "ownership": "University", "city": "Rahuri", "district": "Ahmednagar", "phone": "02426-243213", "lat": 19.3900, "lon": 74.6500, "services": ["Soil Testing", "Seed Testing", "Germination Rate"], "hours": "Mon–Fri 9AM–5PM", "certification": "MPKV Accredited"},
    {"name": "VNMKV Soil Testing Laboratory", "lab_type": "Soil", "ownership": "University", "city": "Parbhani", "district": "Parbhani", "phone": "02452-223801", "lat": 19.2719, "lon": 76.7737, "services": ["Soil Health Card", "NPK Testing", "Micronutrient"], "hours": "Mon–Sat 9AM–4PM", "certification": "VNMKV"},
    {"name": "District Soil Testing Lab – Pune", "lab_type": "Soil", "ownership": "Government", "city": "Pune", "district": "Pune", "phone": "020-25537068", "lat": 18.5204, "lon": 73.8567, "services": ["Soil Nutrient", "Heavy Metal", "pH Testing"], "hours": "Mon–Sat 9AM–5PM", "certification": "ICAR"},
    {"name": "Agri Lab Services – Nagpur", "lab_type": "Both", "ownership": "Private", "city": "Nagpur", "district": "Nagpur", "phone": "0712-2549876", "lat": 21.1458, "lon": 79.0882, "services": ["Soil Testing", "Seed Testing", "Water Quality"], "hours": "Mon–Sat 8AM–6PM", "certification": "ISO 17025"},
    {"name": "Marathwada Agri Soil Lab – Aurangabad", "lab_type": "Soil", "ownership": "Government", "city": "Aurangabad", "district": "Aurangabad", "phone": "0240-2336789", "lat": 19.8762, "lon": 75.3433, "services": ["Soil Nutrient", "pH Testing"], "hours": "Mon–Fri 9AM–5PM", "certification": "ICAR"},
    {"name": "Vidarbha Seed Testing Lab – Amravati", "lab_type": "Seed", "ownership": "Government", "city": "Amravati", "district": "Amravati", "phone": "0721-2660721", "lat": 20.9320, "lon": 77.7523, "services": ["Seed Germination", "Seed Purity", "Moisture Content"], "hours": "Mon–Sat 9AM–5PM", "certification": "ISTA"},
    {"name": "KVK Kolhapur Soil Testing", "lab_type": "Soil", "ownership": "Government", "city": "Kolhapur", "district": "Kolhapur", "phone": "0231-2690344", "lat": 16.7050, "lon": 74.2433, "services": ["Soil Health", "NPK Analysis"], "hours": "Mon–Sat 9AM–4PM", "certification": "ICAR"},
    {"name": "Sangli Agri Testing Centre", "lab_type": "Both", "ownership": "Private", "city": "Sangli", "district": "Sangli", "phone": "0233-2375678", "lat": 16.8524, "lon": 74.5815, "services": ["Soil Testing", "Seed Testing", "Grape Leaf Analysis"], "hours": "Mon–Sat 8AM–6PM", "certification": "ISO 17025"},
    {"name": "Solapur District Soil Lab", "lab_type": "Soil", "ownership": "Government", "city": "Solapur", "district": "Solapur", "phone": "0217-2728901", "lat": 17.6599, "lon": 75.9064, "services": ["Soil Nutrient", "pH Testing", "Micronutrient"], "hours": "Mon–Fri 9AM–5PM", "certification": "ICAR"},
    {"name": "Jalgaon Cotton Seed Lab", "lab_type": "Seed", "ownership": "Private", "city": "Jalgaon", "district": "Jalgaon", "phone": "0257-2224567", "lat": 21.0077, "lon": 75.5626, "services": ["Cotton Seed Testing", "Germination Rate", "Moisture"], "hours": "Mon–Sat 9AM–5PM", "certification": "ISTA"},
    {"name": "Nanded Soil Health Lab", "lab_type": "Soil", "ownership": "Government", "city": "Nanded", "district": "Nanded", "phone": "02462-234567", "lat": 19.1383, "lon": 77.3210, "services": ["Soil Health Card", "NPK Analysis"], "hours": "Mon–Fri 9AM–4PM", "certification": "ICAR"},
    {"name": "Latur Agri Research Lab", "lab_type": "Both", "ownership": "University", "city": "Latur", "district": "Latur", "phone": "02382-254678", "lat": 18.4088, "lon": 76.5604, "services": ["Soil Testing", "Seed Testing", "Soybean Quality"], "hours": "Mon–Sat 9AM–5PM", "certification": "VNMKV"},
    {"name": "Yavatmal Cotton Research Soil Lab", "lab_type": "Soil", "ownership": "Government", "city": "Yavatmal", "district": "Yavatmal", "phone": "07232-245678", "lat": 20.3888, "lon": 78.1204, "services": ["Soil Nutrient", "Cotton Soil Analysis", "Micronutrient"], "hours": "Mon–Fri 9AM–5PM", "certification": "ICAR"},
    {"name": "Satara Agri Lab – Mahabaleshwar", "lab_type": "Soil", "ownership": "Private", "city": "Satara", "district": "Satara", "phone": "02162-234567", "lat": 17.6805, "lon": 73.9872, "services": ["Soil Testing", "Strawberry Soil Analysis"], "hours": "Mon–Sat 9AM–5PM", "certification": "ISO 17025"},
]

# ── Cold Storage ──────────────────────────────────────────────────────────────
STORAGE_DATA = [
    {"name": "Lasalgaon Onion Cold Storage", "storage_type": "Onion Storage", "city": "Lasalgaon", "district": "Nashik", "phone": "02550-234567", "lat": 20.1167, "lon": 74.0333, "crops": ["Onion", "Garlic"], "capacity": 25000, "available": 8000, "temp": "8–12°C", "owner": "Lasalgaon APMC"},
    {"name": "Nashik Grapes Cold Storage", "storage_type": "Fruit Storage", "city": "Nashik", "district": "Nashik", "phone": "0253-2345678", "lat": 19.9975, "lon": 73.7898, "crops": ["Grapes", "Pomegranate", "Strawberry"], "capacity": 18000, "available": 5000, "temp": "0–4°C", "owner": "MH Horticulture Ltd"},
    {"name": "Pune Agri Warehouse – Hadapsar", "storage_type": "Grain Warehouse", "city": "Hadapsar, Pune", "district": "Pune", "phone": "020-26990123", "lat": 18.5094, "lon": 73.9258, "crops": ["Wheat", "Gram", "Soybean"], "capacity": 30000, "available": 12000, "temp": "Ambient", "owner": "FCI Maharashtra"},
    {"name": "Nagpur Orange Cold Storage", "storage_type": "Fruit Storage", "city": "Nagpur", "district": "Nagpur", "phone": "0712-2660987", "lat": 21.1458, "lon": 79.0882, "crops": ["Orange", "Banana", "Mango"], "capacity": 15000, "available": 6000, "temp": "10–14°C", "owner": "Vidarbha Cold Chains"},
    {"name": "Kolhapur Sugarcane Season Warehouse", "storage_type": "Grain Warehouse", "city": "Kolhapur", "district": "Kolhapur", "phone": "0231-2697654", "lat": 16.7050, "lon": 74.2433, "crops": ["Jaggery", "Sugarcane Byproducts"], "capacity": 20000, "available": 9000, "temp": "Ambient", "owner": "Kolhapur Sugar Federation"},
    {"name": "Sangli Grape Pre-Cool Storage", "storage_type": "Cold Storage", "city": "Sangli", "district": "Sangli", "phone": "0233-2301234", "lat": 16.8524, "lon": 74.5815, "crops": ["Grapes", "Banana"], "capacity": 12000, "available": 4500, "temp": "0–4°C", "owner": "Sangli DCCB"},
    {"name": "Solapur Pomegranate Storage", "storage_type": "Fruit Storage", "city": "Solapur", "district": "Solapur", "phone": "0217-2305678", "lat": 17.6599, "lon": 75.9064, "crops": ["Pomegranate", "Tomato"], "capacity": 10000, "available": 3000, "temp": "5–8°C", "owner": "Solapur Horticulture"},
    {"name": "Amravati Cotton Seed Warehouse", "storage_type": "Grain Warehouse", "city": "Amravati", "district": "Amravati", "phone": "0721-2567890", "lat": 20.9320, "lon": 77.7523, "crops": ["Cotton", "Soybean", "Tur"], "capacity": 18000, "available": 7000, "temp": "Ambient", "owner": "Amravati DCC"},
    {"name": "Latur Soybean Storage Hub", "storage_type": "Grain Warehouse", "city": "Latur", "district": "Latur", "phone": "02382-243456", "lat": 18.4088, "lon": 76.5604, "crops": ["Soybean", "Tur", "Gram"], "capacity": 22000, "available": 9000, "temp": "Ambient", "owner": "Latur Agri Warehousing"},
    {"name": "Jalgaon Banana Cold Storage", "storage_type": "Fruit Storage", "city": "Jalgaon", "district": "Jalgaon", "phone": "0257-2245678", "lat": 21.0077, "lon": 75.5626, "crops": ["Banana", "Papaya"], "capacity": 15000, "available": 5000, "temp": "12–15°C", "owner": "Jalgaon Banana Board"},
    {"name": "Aurangabad Multi-Crop Cold Storage", "storage_type": "Cold Storage", "city": "Aurangabad", "district": "Aurangabad", "phone": "0240-2456789", "lat": 19.8762, "lon": 75.3433, "crops": ["Onion", "Tomato", "Grapes", "Pomegranate"], "capacity": 16000, "available": 6500, "temp": "4–10°C", "owner": "Marathwada Cold Chain"},
    {"name": "Satara Strawberry Cold Unit", "storage_type": "Fruit Storage", "city": "Mahabaleshwar, Satara", "district": "Satara", "phone": "02168-260234", "lat": 17.9238, "lon": 73.6567, "crops": ["Strawberry", "Raspberry"], "capacity": 5000, "available": 2000, "temp": "0–2°C", "owner": "Satara Horticulture Coop"},
]

# ── Equipment ─────────────────────────────────────────────────────────────────
EQUIPMENT_DATA = [
    {"name": "John Deere 5310 Tractor", "category": "Tractor", "brand": "John Deere", "model": "5310", "price_day": 2500, "price_hour": 350, "district": "Nashik", "village": "Sinnar", "phone": "9823001111", "lat": 19.861, "lon": 74.004},
    {"name": "Mahindra 275 DI Tractor", "category": "Tractor", "brand": "Mahindra", "model": "275 DI", "price_day": 1800, "price_hour": 250, "district": "Pune", "village": "Khed", "phone": "9823002222", "lat": 18.847, "lon": 73.992},
    {"name": "Claas Crop Tiger Harvester", "category": "Harvester", "brand": "Claas", "model": "Crop Tiger 30", "price_day": 6000, "price_hour": 900, "district": "Nagpur", "village": "Wardha Road", "phone": "9823003333", "lat": 21.088, "lon": 78.956},
    {"name": "Rotavator 7 Feet – Shaktiman", "category": "Rotavator", "brand": "Shaktiman", "model": "7FT", "price_day": 1500, "price_hour": 200, "district": "Kolhapur", "village": "Shirol", "phone": "9823004444", "lat": 16.741, "lon": 74.621},
    {"name": "IdeaForge RYNO Drone Sprayer", "category": "Drone Sprayer", "brand": "IdeaForge", "model": "RYNO", "price_day": 4000, "price_hour": 600, "district": "Nashik", "village": "Niphad", "phone": "9823005555", "lat": 20.082, "lon": 74.109},
    {"name": "Kubota 7 Row Seed Drill", "category": "Seed Drill", "brand": "Kubota", "model": "7-Row", "price_day": 1200, "price_hour": 175, "district": "Amravati", "village": "Daryapur", "phone": "9823006666", "lat": 20.924, "lon": 77.327},
    {"name": "Power Tiller – VST Shakti", "category": "Power Tiller", "brand": "VST", "model": "Shakti 130", "price_day": 1000, "price_hour": 140, "district": "Ratnagiri", "village": "Chiplun", "phone": "9823007777", "lat": 17.531, "lon": 73.509},
    {"name": "Cotton Stalk Puller – Preet", "category": "Cultivator", "brand": "Preet", "model": "PP-CSP", "price_day": 1800, "price_hour": 260, "district": "Yavatmal", "village": "Wani", "phone": "9823008888", "lat": 20.054, "lon": 78.959},
    {"name": "Boom Sprayer 600 Litre", "category": "Sprayer", "brand": "Indo Farm", "model": "B600", "price_day": 1400, "price_hour": 200, "district": "Jalgaon", "village": "Bhusawal", "phone": "9823009999", "lat": 21.050, "lon": 75.789},
    {"name": "Submersible Pump 7.5 HP", "category": "Pump", "brand": "Kirloskar", "model": "7.5HP", "price_day": 800, "price_hour": 110, "district": "Solapur", "village": "Barshi", "phone": "9823010101", "lat": 18.236, "lon": 75.693},
    {"name": "Paddy Thresher – Agri King", "category": "Thresher", "brand": "Agri King", "model": "AK-PT", "price_day": 2200, "price_hour": 320, "district": "Raigad", "village": "Roha", "phone": "9823011111", "lat": 18.441, "lon": 73.126},
    {"name": "Fertilizer Spreader – 150L", "category": "Fertilizer Spreader", "brand": "Fieldking", "model": "FS150", "price_day": 900, "price_hour": 130, "district": "Satara", "village": "Karad", "phone": "9823012222", "lat": 17.290, "lon": 74.185},
    {"name": "Land Leveller – Heavy Duty", "category": "Cultivator", "brand": "Fieldking", "model": "HL-200", "price_day": 2000, "price_hour": 280, "district": "Latur", "village": "Udgir", "phone": "9823013333", "lat": 18.397, "lon": 77.119},
    {"name": "Swaraj 744 FE Tractor", "category": "Tractor", "brand": "Swaraj", "model": "744 FE", "price_day": 2200, "price_hour": 300, "district": "Aurangabad", "village": "Paithan", "phone": "9823014444", "lat": 19.478, "lon": 75.384},
    {"name": "Sonalika Harvester DI 750", "category": "Harvester", "brand": "Sonalika", "model": "DI 750", "price_day": 5500, "price_hour": 800, "district": "Ahmednagar", "village": "Kopargaon", "phone": "9823015555", "lat": 19.888, "lon": 74.474},
]

# ── Mandi Base Prices ─────────────────────────────────────────────────────────
MANDI_BASE = [
    {"mandi": "Lasalgaon", "district": "Nashik", "crop": "Onion", "min": 800, "modal": 1050, "max": 1300, "unit": "Quintal"},
    {"mandi": "Lasalgaon", "district": "Nashik", "crop": "Tomato", "min": 600, "modal": 900, "max": 1200, "unit": "Quintal"},
    {"mandi": "Pune", "district": "Pune", "crop": "Onion", "min": 900, "modal": 1100, "max": 1350, "unit": "Quintal"},
    {"mandi": "Pune", "district": "Pune", "crop": "Tomato", "min": 700, "modal": 1000, "max": 1400, "unit": "Quintal"},
    {"mandi": "Nagpur", "district": "Nagpur", "crop": "Orange", "min": 1500, "modal": 2200, "max": 3000, "unit": "Quintal"},
    {"mandi": "Yavatmal", "district": "Yavatmal", "crop": "Cotton", "min": 5500, "modal": 6000, "max": 6500, "unit": "Quintal"},
    {"mandi": "Amravati", "district": "Amravati", "crop": "Cotton", "min": 5400, "modal": 5900, "max": 6400, "unit": "Quintal"},
    {"mandi": "Latur", "district": "Latur", "crop": "Soybean", "min": 3800, "modal": 4200, "max": 4600, "unit": "Quintal"},
    {"mandi": "Nanded", "district": "Nanded", "crop": "Tur", "min": 5800, "modal": 6400, "max": 7000, "unit": "Quintal"},
    {"mandi": "Solapur", "district": "Solapur", "crop": "Jowar", "min": 2000, "modal": 2600, "max": 3000, "unit": "Quintal"},
    {"mandi": "Jalgaon", "district": "Jalgaon", "crop": "Banana", "min": 800, "modal": 1100, "max": 1400, "unit": "Quintal"},
    {"mandi": "Sangli", "district": "Sangli", "crop": "Grapes", "min": 3500, "modal": 4500, "max": 6000, "unit": "Quintal"},
    {"mandi": "Kolhapur", "district": "Kolhapur", "crop": "Sugarcane", "min": 280, "modal": 320, "max": 360, "unit": "Quintal"},
    {"mandi": "Nashik", "district": "Nashik", "crop": "Grapes", "min": 4000, "modal": 5000, "max": 7000, "unit": "Quintal"},
    {"mandi": "Pune", "district": "Pune", "crop": "Wheat", "min": 2100, "modal": 2350, "max": 2600, "unit": "Quintal"},
    {"mandi": "Aurangabad", "district": "Aurangabad", "crop": "Maize", "min": 1600, "modal": 1900, "max": 2200, "unit": "Quintal"},
    {"mandi": "Solapur", "district": "Solapur", "crop": "Pomegranate", "min": 5000, "modal": 6500, "max": 8000, "unit": "Quintal"},
    {"mandi": "Nagpur", "district": "Nagpur", "crop": "Chilli", "min": 6000, "modal": 8000, "max": 11000, "unit": "Quintal"},
]

async def seed_database():
    async with AsyncSessionLocal() as db:
        # Check if already seeded
        from sqlalchemy import select, func
        count = await db.execute(select(func.count()).select_from(District))
        if count.scalar() > 0:
            print("✅ Database already seeded. Skipping.")
            return
        
        print("🌱 Seeding database...")
        
        # 1. Districts
        district_map = {}
        for d in DISTRICTS:
            dist = District(name=d["name"], region=d["region"], lat=d["lat"], lon=d["lon"])
            db.add(dist)
            await db.flush()
            district_map[d["name"]] = dist
        print(f"  ✅ {len(DISTRICTS)} districts")
        
        # 2. Talukas
        for dist_name, talukas in TALUKAS_BY_DISTRICT.items():
            dist = district_map.get(dist_name)
            if not dist:
                continue
            for t_name in talukas:
                taluka = Taluka(district_id=dist.id, name=t_name, lat=dist.lat+0.05, lon=dist.lon+0.05)
                db.add(taluka)
        await db.flush()
        print(f"  ✅ Talukas seeded")
        
        # 3. Labs
        for ld in LABS_DATA:
            dist = district_map.get(ld["district"])
            lab = Lab(
                name=ld["name"], lab_type=ld["lab_type"], ownership=ld["ownership"],
                city=ld["city"], district_id=dist.id if dist else None,
                phone=ld["phone"], latitude=ld["lat"], longitude=ld["lon"],
                services=json.dumps(ld["services"]), operating_hours=ld["hours"],
                certification=ld.get("certification"), is_verified=True,
            )
            db.add(lab)
        print(f"  ✅ {len(LABS_DATA)} labs")
        
        # 4. Cold Storage
        for sd in STORAGE_DATA:
            dist = district_map.get(sd["district"])
            storage = ColdStorage(
                name=sd["name"], storage_type=sd["storage_type"],
                city=sd["city"], district_id=dist.id if dist else None,
                phone=sd["phone"], latitude=sd["lat"], longitude=sd["lon"],
                supported_crops=json.dumps(sd["crops"]),
                capacity_tons=sd["capacity"], available_capacity=sd["available"],
                temp_range=sd["temp"], owner_name=sd["owner"], is_verified=True,
            )
            db.add(storage)
        print(f"  ✅ {len(STORAGE_DATA)} cold storages")
        
        # 5. Equipment Owner User + Equipment
        owner = User(
            mobile="9999000001", full_name="Demo Equipment Owner",
            password_hash=hash_password("demo1234"),
            role="equipment_owner", is_active=True, is_verified=True,
        )
        db.add(owner)
        await db.flush()
        
        for eq in EQUIPMENT_DATA:
            dist = district_map.get(eq["district"])
            equipment = Equipment(
                owner_id=owner.id, equipment_name=eq["name"], category=eq["category"],
                brand=eq["brand"], model=eq["model"],
                price_per_day=eq["price_day"], price_per_hour=eq["price_hour"],
                district_id=dist.id if dist else None,
                latitude=eq["lat"], longitude=eq["lon"],
                contact_number=eq["phone"], availability_status="available",
                image_urls="[]", is_active=True,
            )
            db.add(equipment)
        print(f"  ✅ {len(EQUIPMENT_DATA)} equipment listings")
        
        # 6. Mandi Prices (initial seed)
        today = datetime.utcnow().strftime("%Y-%m-%d")
        for mp in MANDI_BASE:
            dist = district_map.get(mp["district"])
            mandi = MandiPrice(
                mandi_name=mp["mandi"], district_id=dist.id if dist else None,
                district_name=mp["district"], crop=mp["crop"],
                min_price=mp["min"], modal_price=mp["modal"], max_price=mp["max"],
                unit=mp["unit"], price_date=today, trend="stable",
            )
            db.add(mandi)
        print(f"  ✅ {len(MANDI_BASE)} mandi prices")
        
        # 7. Demo Farmer
        farmer_user = User(
            mobile="9800000001", email="farmer@mahakrushi.in", full_name="Ramesh Patil",
            password_hash=hash_password("farm1234"),
            role="farmer", is_active=True, is_verified=True,
        )
        db.add(farmer_user)
        await db.flush()
        
        nashik = district_map.get("Nashik")
        farmer_profile = FarmerProfile(
            user_id=farmer_user.id, gender="Male", date_of_birth="1985-06-15",
            district_id=nashik.id if nashik else None,
            full_address="Village Lasalgaon, Nashik, Maharashtra",
            latitude=20.1167, longitude=74.0333,
            farm_size_acres=5.5, soil_type="Black Cotton",
            irrigation_type="Drip", primary_crop="Onion", secondary_crop="Wheat",
        )
        db.add(farmer_profile)
        print("  ✅ Demo users (farmer + equipment owner)")
        
        await db.commit()
        print("\n🎉 Database seeded successfully!")

if __name__ == "__main__":
    async def standalone():
        from database import create_tables
        await create_tables()
        await seed_database()
    asyncio.run(standalone())
