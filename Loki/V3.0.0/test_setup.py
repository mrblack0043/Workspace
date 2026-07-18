#!/usr/bin/env python3
\"\"\"
Simple test to validate Loki V3.0.0 setup
\"\"\"

import sys
import importlib

def test_imports():
    \"\"\"Test if all required modules can be imported\"\"\"
    modules_to_test = [
        'config.settings',
        'config.database',
        'models.database',
        'schemas.api',
        'utils.auth',
        'app.main',
        'app.bot_manager'
    ]
    
    print(\"🧪 Testing module imports...\")
    
    for module in modules_to_test:
        try:
            importlib.import_module(module)
            print(f\"✅ {module}\")
        except ImportError as e:
            print(f\"❌ {module}: {e}\")
            return False
    
    return True

def test_settings():
    \"\"\"Test settings configuration\"\"\"
    try:
        from config.settings import settings
        print(f\"📍 App Name: {settings.app_name}\")
        print(f\"📍 Version: {settings.app_version}\")
        print(f\"📍 Host: {settings.host}:{settings.port}\")
        return True
    except Exception as e:
        print(f\"❌ Settings error: {e}\")
        return False

def main():
    \"\"\"Run all tests\"\"\"
    print(\"🔥 Loki V3.0.0 Setup Validation\")
    print(\"=\" * 40)
    
    tests_passed = 0
    total_tests = 2
    
    if test_imports():
        tests_passed += 1
        print(\"\n✅ Import test passed\")
    else:
        print(\"\n❌ Import test failed\")
    
    print(\"\n\" + \"-\" * 40)
    
    if test_settings():
        tests_passed += 1
        print(\"\n✅ Settings test passed\")
    else:
        print(\"\n❌ Settings test failed\")
    
    print(\"\n\" + \"=\" * 40)
    print(f\"📊 Tests passed: {tests_passed}/{total_tests}\")
    
    if tests_passed == total_tests:
        print(\"🎉 All tests passed! Loki V3.0.0 is ready to run.\")
        return 0
    else:
        print(\"💥 Some tests failed. Please check the errors above.\")
        return 1

if __name__ == \"__main__\":
    sys.exit(main())"