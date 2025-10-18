#!/usr/bin/env python3
"""
Test runner script for the Educator Administrative Assistant
"""
import subprocess
import sys
import os


def run_command(command, description):
    """Run a command and handle errors"""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed with exit code {e.returncode}")
        return False


def run_unit_tests():
    """Run unit tests"""
    return run_command("pytest tests/ -v -m unit", "Running unit tests")


def run_integration_tests():
    """Run integration tests"""
    return run_command("pytest tests/ -v -m integration", "Running integration tests")


def run_all_tests():
    """Run all tests"""
    return run_command("pytest tests/ -v", "Running all tests")


def run_tests_with_coverage():
    """Run tests with coverage report"""
    return run_command("pytest tests/ -v --cov=app --cov-report=html --cov-report=term-missing", 
                      "Running tests with coverage")


def run_specific_test(test_file):
    """Run a specific test file"""
    return run_command(f"pytest {test_file} -v", f"Running {test_file}")


def main():
    """Main test runner function"""
    if len(sys.argv) < 2:
        print("🧪 Test Runner for Educator Administrative Assistant")
        print("=" * 50)
        print("Usage: python scripts/run_tests.py <command>")
        print("\nCommands:")
        print("  unit          - Run unit tests")
        print("  integration   - Run integration tests")
        print("  all           - Run all tests")
        print("  coverage      - Run tests with coverage")
        print("  <test_file>   - Run specific test file")
        print("\nExamples:")
        print("  python scripts/run_tests.py unit")
        print("  python scripts/run_tests.py coverage")
        print("  python scripts/run_tests.py tests/test_auth.py")
        sys.exit(1)
    
    command = sys.argv[1]
    
    print("🧪 Running tests for Educator Administrative Assistant...")
    print("=" * 60)
    
    success = False
    
    if command == "unit":
        success = run_unit_tests()
    elif command == "integration":
        success = run_integration_tests()
    elif command == "all":
        success = run_all_tests()
    elif command == "coverage":
        success = run_tests_with_coverage()
    else:
        # Assume it's a specific test file
        if os.path.exists(command):
            success = run_specific_test(command)
        else:
            print(f"❌ Test file {command} not found")
            sys.exit(1)
    
    print("=" * 60)
    if success:
        print("🎉 All tests passed successfully!")
        sys.exit(0)
    else:
        print("❌ Some tests failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()
