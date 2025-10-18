#!/usr/bin/env python3
"""
Development setup script for the Educator Administrative Assistant
"""
import os
import sys
import subprocess
import secrets
from pathlib import Path


def run_command(command, description):
    """Run a command and handle errors"""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return result.stdout
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e.stderr}")
        return None


def create_env_file():
    """Create .env file from template"""
    env_file = Path(".env")
    env_example = Path("env.example")
    
    if env_file.exists():
        print("📄 .env file already exists")
        return
    
    if not env_example.exists():
        print("❌ env.example file not found")
        return
    
    print("📄 Creating .env file from template...")
    
    # Generate secure secret key
    secret_key = secrets.token_urlsafe(32)
    
    # Read template and replace values
    with open(env_example, 'r') as f:
        content = f.read()
    
    # Replace placeholder values
    content = content.replace('your_openai_api_key_here', 'your_openai_api_key_here')
    content = content.replace('your_secret_key_here', secret_key)
    
    with open(env_file, 'w') as f:
        f.write(content)
    
    print("✅ .env file created successfully")
    print("⚠️  Please update OPENAI_API_KEY in .env file")


def setup_database():
    """Set up the database"""
    print("🗄️ Setting up database...")
    
    try:
        from app.models.database import Base, engine
        Base.metadata.create_all(bind=engine)
        print("✅ Database tables created successfully")
    except Exception as e:
        print(f"❌ Database setup failed: {e}")


def install_dependencies():
    """Install Python dependencies"""
    print("📦 Installing Python dependencies...")
    
    if not run_command("pip install -r requirements.txt", "Installing dependencies"):
        print("❌ Failed to install dependencies")
        return False
    
    return True


def run_tests():
    """Run the test suite"""
    print("🧪 Running tests...")
    
    if not run_command("pytest tests/ -v", "Running test suite"):
        print("⚠️  Some tests failed, but setup can continue")
        return False
    
    return True


def create_sample_data():
    """Create sample data for development"""
    print("📊 Creating sample data...")
    
    try:
        from app.models.database import Educator, get_db
        from app.auth import get_password_hash
        
        # Create a sample educator
        db = next(get_db())
        
        # Check if sample educator already exists
        existing_educator = db.query(Educator).filter(Educator.email == "demo@university.edu").first()
        if existing_educator:
            print("📊 Sample educator already exists")
            return
        
        sample_educator = Educator(
            email="demo@university.edu",
            name="Demo Educator",
            department="Computer Science",
            position="Assistant Professor",
            password_hash=get_password_hash("demo123"),
            is_active=True
        )
        
        db.add(sample_educator)
        db.commit()
        
        print("✅ Sample educator created:")
        print("   Email: demo@university.edu")
        print("   Password: demo123")
        
    except Exception as e:
        print(f"❌ Failed to create sample data: {e}")


def main():
    """Main setup function"""
    print("🚀 Setting up Educator Administrative Assistant for development...")
    print("=" * 60)
    
    # Check Python version
    if sys.version_info < (3, 11):
        print("❌ Python 3.11 or higher is required")
        sys.exit(1)
    
    # Create .env file
    create_env_file()
    
    # Install dependencies
    if not install_dependencies():
        print("❌ Setup failed at dependency installation")
        sys.exit(1)
    
    # Set up database
    setup_database()
    
    # Create sample data
    create_sample_data()
    
    # Run tests
    run_tests()
    
    print("=" * 60)
    print("🎉 Setup completed successfully!")
    print("\n📋 Next steps:")
    print("1. Update OPENAI_API_KEY in .env file")
    print("2. Run the application: uvicorn app.main:app --reload")
    print("3. Visit http://localhost:8000/docs for API documentation")
    print("4. Login with demo@university.edu / demo123")
    print("\n🔧 Development commands:")
    print("- Run tests: pytest")
    print("- Run with coverage: pytest --cov=app")
    print("- Format code: black app/ tests/")
    print("- Lint code: flake8 app/ tests/")


if __name__ == "__main__":
    main()
