import socket
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text

REGIONS = [
    "ap-south-1", "ap-southeast-1", "ap-southeast-2", "ap-northeast-1",
    "us-east-1", "us-east-2", "us-west-1", "us-west-2",
    "eu-west-1", "eu-west-2", "eu-central-1"
]

PROJECT_REF = "unvpwypiekagsbwmcunl"
PASSWORD = "5m8anmHFSsd*npq"

async def test_region(region):
    host = f"aws-0-{region}.pooler.supabase.com"
    user = f"postgres.{PROJECT_REF}"
    url = f"postgresql+asyncpg://{user}:{PASSWORD}@{host}:6543/postgres"
    
    print(f"Checking {region} ({host})...")
    try:
        engine = create_async_engine(url, connect_args={"command_timeout": 5})
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
            print(f"✅ FOUND! Region: {region}")
            return region
    except Exception as e:
        err_msg = str(e)
        if "Tenant or user not found" in err_msg:
            print(f"❌ {region}: Tenant not found")
        elif "getaddrinfo failed" in err_msg:
            print(f"❌ {region}: Host not resolved")
        else:
            print(f"❓ {region}: {err_msg[:50]}")
    finally:
        await engine.dispose()
    return None

async def main():
    for region in REGIONS:
        res = await test_region(region)
        if res:
            print(f"\n🎉 SUCCESS! Use this region: {res}")
            break
    else:
        print("\n😔 No common region found. Please check Supabase dashboard.")

if __name__ == "__main__":
    asyncio.run(main())
