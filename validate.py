#!/usr/bin/env python3
"""
Validation script for YoMa Toons Automation Platform.
Checks if all components are properly configured and running.
"""

import requests
import time
import sys
import os
from pathlib import Path

def check_service(url, name, timeout=10):
    """Check if a service is responding."""
    try:
        response = requests.get(url, timeout=timeout)
        if response.status_code == 200:
            print(f"✅ {name} is running at {url}")
            return True
        else:
            print(f"❌ {name} returned status {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ {name} is not accessible: {e}")
        return False

def check_file_exists(file_path, description):
    """Check if a file exists."""
    if os.path.exists(file_path):
        print(f"✅ {description}: {file_path}")
        return True
    else:
        print(f"❌ {description} missing: {file_path}")
        return False

def check_directory_exists(dir_path, description):
    """Check if a directory exists."""
    if os.path.exists(dir_path) and os.path.isdir(dir_path):
        print(f"✅ {description}: {dir_path}")
        return True
    else:
        print(f"❌ {description} missing: {dir_path}")
        return False

def main():
    """Main validation function."""
    print("🔍 Validating YoMa Toons Automation Platform...")
    print("=" * 50)
    
    all_checks_passed = True
    
    # Check project structure
    print("\n📁 Checking project structure...")
    required_dirs = [
        "backend",
        "frontend", 
        "backend/app",
        "backend/app/api",
        "backend/app/utils",
        "uploads",
        "resources"
    ]
    
    for dir_path in required_dirs:
        if not check_directory_exists(dir_path, f"Directory"):
            all_checks_passed = False
    
    # Check key files
    print("\n📄 Checking key files...")
    required_files = [
        "docker-compose.yml",
        "env.example",
        "README.md",
        "backend/Dockerfile",
        "backend/requirements.txt",
        "backend/app/main.py",
        "backend/app/models.py",
        "backend/app/tasks.py",
        "frontend/Dockerfile",
        "frontend/package.json",
        "frontend/src/App.jsx"
    ]
    
    for file_path in required_files:
        if not check_file_exists(file_path, "File"):
            all_checks_passed = False
    
    # Check environment file
    print("\n🔧 Checking configuration...")
    if os.path.exists(".env"):
        print("✅ Environment file exists: .env")
        
        # Check for required environment variables
        with open(".env", "r") as f:
            env_content = f.read()
            
        required_vars = [
            "DATABASE_URL",
            "REDIS_URL", 
            "JWT_SECRET",
            "OPENAI_API_KEY",
            "GOOGLE_SERVICE_ACCOUNT_JSON",
            "GOOGLE_DRIVE_BASE_FOLDER_ID"
        ]
        
        missing_vars = []
        for var in required_vars:
            if var not in env_content:
                missing_vars.append(var)
        
        if missing_vars:
            print(f"⚠️  Missing environment variables: {', '.join(missing_vars)}")
            print("   Please update your .env file with the required values.")
        else:
            print("✅ All required environment variables are configured")
    else:
        print("❌ Environment file missing: .env")
        print("   Please copy env.example to .env and configure it.")
        all_checks_passed = False
    
    # Check if services are running (if Docker is available)
    print("\n🐳 Checking Docker services...")
    try:
        import subprocess
        result = subprocess.run(["docker", "ps"], capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ Docker is running")
            
            # Check for running containers
            if "yomatoons" in result.stdout:
                print("✅ YoMa Toons containers are running")
                
                # Check service endpoints
                print("\n🌐 Checking service endpoints...")
                services = [
                    ("http://localhost:8000/health", "Backend API"),
                    ("http://localhost:3000", "Frontend"),
                    ("http://localhost:8000/docs", "API Documentation")
                ]
                
                for url, name in services:
                    if not check_service(url, name, timeout=5):
                        all_checks_passed = False
            else:
                print("⚠️  YoMa Toons containers not found")
                print("   Run: docker-compose up -d")
        else:
            print("❌ Docker is not running or not accessible")
            all_checks_passed = False
    except FileNotFoundError:
        print("❌ Docker is not installed")
        all_checks_passed = False
    except Exception as e:
        print(f"❌ Error checking Docker: {e}")
        all_checks_passed = False
    
    # Summary
    print("\n" + "=" * 50)
    if all_checks_passed:
        print("🎉 All checks passed! The platform is ready to use.")
        print("\n📱 Access your applications:")
        print("   Frontend: http://localhost:3000")
        print("   Backend API: http://localhost:8000")
        print("   API Documentation: http://localhost:8000/docs")
        print("\n👤 Default login credentials:")
        print("   Superadmin: admin@yomatoons.com / admin123")
        print("   Admin: admin@example.com / admin123")
        print("   User: user@example.com / user123")
    else:
        print("❌ Some checks failed. Please review the issues above.")
        print("\n🔧 Common solutions:")
        print("   1. Run: docker-compose up --build -d")
        print("   2. Check your .env file configuration")
        print("   3. Ensure all required API keys are set")
        print("   4. Check Docker is running")
        sys.exit(1)

if __name__ == "__main__":
    main()
