#!/usr/bin/env python
"""
Example 4: Using ASTRA Tools

Demonstrates how to use ASTRA's tool modules for various operations:
shell commands, file system, browser automation, and vision.
"""

from tools import shell, fs
from tools.browser import Browser
from tools.vision import Vision
import os


def example_shell_commands():
    """Example: Execute shell commands safely."""
    print("\n📝 SHELL COMMANDS EXAMPLE")
    print("=" * 50)
    
    # Simple command
    cmd = "python --version"
    print(f"Executing: {cmd}")
    exit_code, stdout, stderr = shell.execute_command(cmd)
    
    print(f"Exit code: {exit_code}")
    print(f"Output: {stdout}")
    
    # Command with sandbox
    print("\n✓ Shell commands executed safely in sandbox")


def example_filesystem_operations():
    """Example: File system operations."""
    print("\n📁 FILESYSTEM OPERATIONS EXAMPLE")
    print("=" * 50)
    
    # Create directory
    test_dir = "/sandbox/test_example"
    print(f"Creating directory: {test_dir}")
    fs.create_directory(test_dir)
    
    # Create files
    files = [
        ("file1.txt", "This is file 1"),
        ("file2.py", 'print("Hello from ASTRA")'),
    ]
    
    for filename, content in files:
        filepath = os.path.join(test_dir, filename)
        print(f"Creating file: {filename}")
        fs.create_file(filepath, content)
    
    # List files
    print(f"\nFiles in {test_dir}:")
    file_list = fs.list_directory(test_dir)
    for f in file_list:
        print(f"  - {f}")
    
    # Read file
    file_path = os.path.join(test_dir, "file1.txt")
    content = fs.read_file(file_path)
    print(f"\nContent of file1.txt: {content}")
    
    # Get file info
    exists = fs.file_exists(file_path)
    size = fs.get_file_size(file_path) if exists else 0
    print(f"File exists: {exists}, Size: {size} bytes")
    
    print("\n✓ File system operations completed")


def example_browser_automation():
    """Example: Web automation with Playwright."""
    print("\n🌐 BROWSER AUTOMATION EXAMPLE")
    print("=" * 50)
    
    browser = Browser()
    
    print("Navigating to website...")
    browser.navigate("https://example.com")
    browser.wait_for_load()
    
    # Extract text
    print("Extracting page text...")
    text = browser.extract_text()
    print(f"Found text (first 100 chars): {text[:100]}...")
    
    # Get HTML
    print("Retrieving HTML...")
    html = browser.get_html()
    print(f"HTML length: {len(html)} characters")
    
    # Take screenshot
    print("Capturing screenshot...")
    screenshot_path = "/sandbox/example_screenshot.png"
    browser.take_screenshot(screenshot_path)
    print(f"Screenshot saved to: {screenshot_path}")
    
    print("\n✓ Browser automation completed")


def example_vision_capabilities():
    """Example: Vision and OCR capabilities."""
    print("\n👁️  VISION & OCR EXAMPLE")
    print("=" * 50)
    
    vision = Vision()
    
    # OCR example
    print("Performing OCR on image...")
    # Note: In real usage, you'd have an actual image file
    try:
        text = vision.ocr("/path/to/image.png")
        print(f"Extracted text: {text[:100]}...")
    except FileNotFoundError:
        print("(Image file not found - this is expected in demo)")
    
    # Image analysis
    print("\nAnalyzing image...")
    try:
        description = vision.analyze_image("/path/to/image.png")
        print(f"Description: {description}")
    except FileNotFoundError:
        print("(Image file not found - this is expected in demo)")
    
    # UI element detection
    print("\nDetecting UI elements...")
    try:
        buttons = vision.find_ui_elements(
            "/path/to/screenshot.png",
            element_type="button"
        )
        print(f"Found {len(buttons)} buttons")
        for btn in buttons:
            print(f"  - Button at {btn['location']}")
    except FileNotFoundError:
        print("(Screenshot file not found - this is expected in demo)")
    
    print("\n✓ Vision capabilities demonstrated")


def main():
    """Run all tool examples."""
    
    print("🛠️  ASTRA TOOLS DEMONSTRATION")
    print("=" * 50)
    print("Showcasing various ASTRA tool modules")
    
    # Run examples
    example_shell_commands()
    example_filesystem_operations()
    example_browser_automation()
    example_vision_capabilities()
    
    print("\n" + "=" * 50)
    print("✅ Tools demonstration complete!")
    print("\nAvailable tools in ASTRA:")
    print("  • Shell: Execute commands safely")
    print("  • Filesystem: Create, read, modify, delete files")
    print("  • Browser: Web automation and scraping")
    print("  • Vision: OCR and image analysis")
    print("  • And more: Unity, Voice, Research agents...")


if __name__ == "__main__":
    main()
