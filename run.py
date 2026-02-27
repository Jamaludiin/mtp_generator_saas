#!/usr/bin/env python
"""
Development server runner for MTP Generator SaaS.

Usage:
    python run.py          # Run development server
    python run.py setup    # Set up the project (install deps, migrate, create superuser)
"""
import os
import sys
import subprocess


def run_command(cmd, capture=False):
    """Run a shell command."""
    print(f"\n→ Running: {cmd}")
    if capture:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return subprocess.run(cmd, shell=True)


def setup_project():
    """Set up the project for first run."""
    print("\n" + "="*60)
    print("🚀 Setting up MTP Generator SaaS")
    print("="*60)
    
    # Create virtual environment if it doesn't exist
    if not os.path.exists('.venv'):
        print("\n📦 Creating virtual environment...")
        run_command('python3 -m venv .venv')
    
    # Determine pip path
    pip = '.venv/bin/pip' if os.path.exists('.venv/bin/pip') else '.venv/Scripts/pip'
    python = '.venv/bin/python' if os.path.exists('.venv/bin/python') else '.venv/Scripts/python'
    
    # Install dependencies
    print("\n📥 Installing dependencies...")
    run_command(f'{pip} install --upgrade pip')
    run_command(f'{pip} install -r requirements.txt')
    
    # Set environment variable
    os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings.development'
    
    # Run migrations
    print("\n🗄️ Running database migrations...")
    run_command(f'{python} manage.py migrate')
    
    # Create superuser
    print("\n👤 Creating superuser...")
    print("   You'll be prompted to enter email and password.")
    run_command(f'{python} manage.py createsuperuser')
    
    print("\n" + "="*60)
    print("✅ Setup complete!")
    print("="*60)
    print("\nTo run the development server:")
    print("  source .venv/bin/activate  # or .venv\\Scripts\\activate on Windows")
    print("  python manage.py runserver")
    print("\nOr simply run: python run.py")
    print("\nThen open: http://localhost:8000")


def run_server():
    """Run the development server."""
    print("\n" + "="*60)
    print("🚀 Starting MTP Generator SaaS Development Server")
    print("="*60)
    
    # Determine python path
    python = '.venv/bin/python' if os.path.exists('.venv/bin/python') else '.venv/Scripts/python'
    
    if not os.path.exists(python):
        print("\n⚠️  Virtual environment not found.")
        print("   Run 'python run.py setup' first.")
        sys.exit(1)
    
    # Check if database exists
    if not os.path.exists('db.sqlite3'):
        print("\n⚠️  Database not found. Running setup...")
        run_command(f'{python} manage.py migrate')
    
    # Set environment
    os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings.development'
    
    print("\n🌐 Server starting at: http://localhost:8000")
    print("   Admin panel: http://localhost:8000/admin/")
    print("   Press Ctrl+C to stop\n")
    
    run_command(f'{python} manage.py runserver')


if __name__ == '__main__':
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    if len(sys.argv) > 1 and sys.argv[1] == 'setup':
        setup_project()
    else:
        run_server()
