#!/usr/bin/env python3
"""
Resume AI Quick Start Script
============================

This script provides a simple way to start the Resume AI application
for development and testing purposes.

Usage:
    python start.py                    # Start with default settings
    python start.py --port 8080        # Start on custom port
    python start.py --dev              # Start in development mode
    python start.py --help             # Show help
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path


def check_requirements():
    """Check if basic requirements are met."""
    print("🔍 Checking requirements...")
    
    # Check Python version
    if sys.version_info < (3, 11):
        print("❌ Python 3.11+ is required")
        return False
    
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor}")
    
    # Check if .env file exists
    env_file = Path(".env")
    if not env_file.exists():
        print("⚠️  .env file not found")
        print("📋 Creating .env from .env.example...")
        
        if Path(".env.example").exists():
            import shutil
            shutil.copy(".env.example", ".env")
            print("✅ .env file created")
            print("📝 Please edit .env file and add your OpenAI API key")
            return False
        else:
            print("❌ .env.example not found")
            return False
    
    # Check if OpenAI API key is set
    from dotenv import load_dotenv
    load_dotenv()
    
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "sk-your-openai-api-key-here":
        print("❌ OpenAI API key not configured")
        print("📝 Please edit .env file and add your OpenAI API key")
        return False
    
    print("✅ OpenAI API key configured")
    return True


def install_dependencies():
    """Install project dependencies."""
    print("📦 Installing dependencies...")
    
    try:
        # Install project in development mode
        subprocess.run([
            sys.executable, "-m", "pip", "install", "-e", ".[dev]"
        ], check=True, capture_output=True)
        
        print("✅ Dependencies installed")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        print("💡 Try running: pip install -e .[dev]")
        return False


def start_server(host="0.0.0.0", port=8000, reload=True):
    """Start the FastAPI server."""
    print(f"🚀 Starting Resume AI server...")
    print(f"📍 Server will be available at: http://localhost:{port}")
    print(f"📖 API documentation: http://localhost:{port}/docs")
    print(f"🔧 Alternative docs: http://localhost:{port}/redoc")
    print()
    print("⏹️  Press Ctrl+C to stop the server")
    print()
    
    try:
        # Start the server using uvicorn
        cmd = [
            sys.executable, "-m", "uvicorn",
            "src.resume_ai.api.app:app",
            "--host", host,
            "--port", str(port),
        ]
        
        if reload:
            cmd.append("--reload")
        
        subprocess.run(cmd)
        
    except KeyboardInterrupt:
        print("\n👋 Server stopped")
    except Exception as e:
        print(f"❌ Failed to start server: {e}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Resume AI Quick Start Script",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python start.py                 # Start with defaults
  python start.py --port 8080     # Custom port
  python start.py --dev           # Development mode
  python start.py --no-install    # Skip dependency installation
        """
    )
    
    parser.add_argument(
        "--host", 
        default="0.0.0.0", 
        help="Host to bind to (default: 0.0.0.0)"
    )
    parser.add_argument(
        "--port", 
        type=int, 
        default=8000, 
        help="Port to bind to (default: 8000)"
    )
    parser.add_argument(
        "--dev", 
        action="store_true", 
        help="Enable development mode with auto-reload"
    )
    parser.add_argument(
        "--no-install", 
        action="store_true", 
        help="Skip dependency installation"
    )
    parser.add_argument(
        "--check-only", 
        action="store_true", 
        help="Only check requirements, don't start server"
    )
    
    args = parser.parse_args()
    
    print("🎯 Resume AI - Quick Start")
    print("=" * 50)
    
    # Check requirements
    if not check_requirements():
        print("\n💡 Setup required before starting the server")
        return 1
    
    if args.check_only:
        print("✅ All requirements met!")
        return 0
    
    # Install dependencies
    if not args.no_install:
        if not install_dependencies():
            return 1
    
    # Start server
    start_server(
        host=args.host,
        port=args.port,
        reload=args.dev
    )
    
    return 0


if __name__ == "__main__":
    sys.exit(main())