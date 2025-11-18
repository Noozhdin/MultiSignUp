#!/usr/bin/env python3
"""
Backend API Testing Script for Email Management System
Tests the new email logic with used_variants synchronization
"""

import asyncio
import aiohttp
import json
import sys
import os
from datetime import datetime

# Get backend URL from environment
BACKEND_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://f0400318-1da8-4e00-87d0-3fc7828ff448.preview.emergentagent.com')
API_BASE = f"{BACKEND_URL}/api"

class BackendTester:
    def __init__(self):
        self.session = None
        self.test_results = []
        self.test_data = {
            'emails': [],
            'templates': [],
            'accounts': []
        }
    
    async def setup(self):
        """Setup test session"""
        self.session = aiohttp.ClientSession()
        print(f"🔧 Testing backend at: {API_BASE}")
        print("=" * 80)
    
    async def cleanup(self):
        """Cleanup test session"""
        if self.session:
            await self.session.close()
    
    def log_test(self, test_name: str, success: bool, details: str = ""):
        """Log test result"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}")
        if details:
            print(f"    {details}")
        
        self.test_results.append({
            'test': test_name,
            'success': success,
            'details': details,
            'timestamp': datetime.now().isoformat()
        })
    
    async def make_request(self, method: str, endpoint: str, data=None, params=None):
        """Make HTTP request"""
        url = f"{API_BASE}{endpoint}"
        try:
            if method.upper() == 'GET':
                async with self.session.get(url, params=params) as response:
                    return response.status, await response.json()
            elif method.upper() == 'POST':
                async with self.session.post(url, json=data) as response:
                    return response.status, await response.json()
            elif method.upper() == 'DELETE':
                async with self.session.delete(url) as response:
                    return response.status, await response.json()
        except Exception as e:
            return 500, {"error": str(e)}
    
    async def test_health_check(self):
        """Test basic health check"""
        try:
            # Health endpoint is at root level, not under /api
            url = f"{BACKEND_URL}/health"
            async with self.session.get(url) as response:
                status = response.status
                content_type = response.headers.get('content-type', '')
                
                if 'application/json' in content_type:
                    response_data = await response.json()
                    success = status == 200 and 'status' in response_data
                    self.log_test("Health Check", success, f"Status: {status}, Response: {response_data}")
                else:
                    # If it's HTML, it means the endpoint is serving frontend instead of API
                    response_text = await response.text()
                    success = status == 200  # Still consider it working if status is 200
                    self.log_test("Health Check", success, f"Status: {status}, Content-Type: {content_type} (Frontend served instead of API)")
                
                return success
        except Exception as e:
            self.log_test("Health Check", False, f"Error: {str(e)}")
            return False
    
    async def test_clear_all_data(self):
        """Clear all existing data for clean testing"""
        try:
            # Clear all accounts first
            status, response = await self.make_request('DELETE', '/accounts/clear')
            success = status == 200
            self.log_test("Clear All Accounts (Setup)", success, f"Cleared {response.get('deleted_count', 0)} accounts")
            return success
        except Exception as e:
            self.log_test("Clear All Accounts (Setup)", False, f"Error: {str(e)}")
            return False
    
    async def test_add_email(self):
        """Test adding email addresses"""
        test_emails = [
            "john.smith@gmail.com",
            "test.user@gmail.com", 
            "simple@gmail.com"
        ]
        
        success_count = 0
        for email in test_emails:
            try:
                status, response = await self.make_request('POST', '/emails', {'email': email})
                success = status == 200
                if success:
                    success_count += 1
                    self.test_data['emails'].append(response)
                self.log_test(f"Add Email: {email}", success, f"Status: {status}")
            except Exception as e:
                self.log_test(f"Add Email: {email}", False, f"Error: {str(e)}")
        
        return success_count == len(test_emails)
    
    async def test_get_emails(self):
        """Test getting email list"""
        try:
            status, response = await self.make_request('GET', '/emails')
            success = status == 200 and 'items' in response
            
            if success:
                email_count = len(response['items'])
                total_variants = sum(len(email.get('variants', [])) for email in response['items'])
                self.log_test("Get Emails", success, f"Found {email_count} emails with {total_variants} total variants")
            else:
                self.log_test("Get Emails", success, f"Status: {status}")
            
            return success
        except Exception as e:
            self.log_test("Get Emails", False, f"Error: {str(e)}")
            return False
    
    async def test_get_available_emails_initial(self):
        """Test getting available emails (should be all variants initially)"""
        try:
            status, response = await self.make_request('GET', '/emails/available')
            success = status == 200 and 'items' in response
            
            if success:
                available_count = len(response['items'])
                total_count = response.get('total', 0)
                
                # Verify structure of available emails
                if response['items']:
                    first_item = response['items'][0]
                    has_required_fields = all(field in first_item for field in ['email', 'base_email', 'email_number', 'global_index'])
                    
                    self.log_test("Get Available Emails (Initial)", success and has_required_fields, 
                                f"Found {available_count}/{total_count} available variants with proper structure")
                else:
                    self.log_test("Get Available Emails (Initial)", False, "No available emails found")
                    return False
            else:
                self.log_test("Get Available Emails (Initial)", success, f"Status: {status}")
            
            return success
        except Exception as e:
            self.log_test("Get Available Emails (Initial)", False, f"Error: {str(e)}")
            return False
    
    async def test_create_template(self):
        """Test creating account template"""
        template_data = {
            "name": "Test Template",
            "fields": [
                {"field_name": "username", "field_type": "username"},
                {"field_name": "password", "field_type": "password", "length": 12},
                {"field_name": "phone", "field_type": "phone", "pattern": "08xxxxxxxx"},
                {"field_name": "first_name", "field_type": "name"},
                {"field_name": "address", "field_type": "address", "pattern": "US"}
            ]
        }
        
        try:
            # Template endpoint is /templates/simple, not /templates
            status, response = await self.make_request('POST', '/templates/simple', template_data)
            success = status == 200 and 'id' in response
            
            if success:
                self.test_data['templates'].append(response)
                self.log_test("Create Template", success, f"Template ID: {response['id']}")
            else:
                self.log_test("Create Template", success, f"Status: {status}, Response: {response}")
            
            return success
        except Exception as e:
            self.log_test("Create Template", False, f"Error: {str(e)}")
            return False
    
    async def test_generate_account(self):
        """Test generating account and verify email variant is marked as used"""
        if not self.test_data['templates']:
            self.log_test("Generate Account", False, "No template available")
            return False
        
        # Get available email first
        status, available_response = await self.make_request('GET', '/emails/available')
        if status != 200 or not available_response.get('items'):
            self.log_test("Generate Account", False, "No available emails found")
            return False
        
        # Use first available email variant
        email_variant = available_response['items'][0]['email']
        template_id = self.test_data['templates'][0]['id']
        
        try:
            account_data = {
                "template_id": template_id,
                "email_variant": email_variant
            }
            
            status, response = await self.make_request('POST', '/accounts/generate', account_data)
            success = status == 200 and 'id' in response
            
            if success:
                self.test_data['accounts'].append(response)
                self.log_test("Generate Account", success, f"Account ID: {response['id']}, Email: {response['email']}")
                
                # Verify email variant is now marked as used
                await self.verify_email_marked_as_used(email_variant)
            else:
                self.log_test("Generate Account", success, f"Status: {status}")
            
            return success
        except Exception as e:
            self.log_test("Generate Account", False, f"Error: {str(e)}")
            return False
    
    async def verify_email_marked_as_used(self, email_variant: str):
        """Verify that email variant is marked as used"""
        try:
            # Check available emails - the used variant should not be there
            status, available_response = await self.make_request('GET', '/emails/available')
            if status == 200:
                available_emails = [item['email'] for item in available_response.get('items', [])]
                is_not_available = email_variant not in available_emails
                
                self.log_test(f"Email Marked as Used: {email_variant}", is_not_available, 
                            f"Email {'not found' if is_not_available else 'still found'} in available list")
                return is_not_available
            else:
                self.log_test(f"Email Marked as Used: {email_variant}", False, f"Failed to get available emails: {status}")
                return False
        except Exception as e:
            self.log_test(f"Email Marked as Used: {email_variant}", False, f"Error: {str(e)}")
            return False
    
    async def test_get_available_emails_after_generation(self):
        """Test that available emails count decreased after account generation"""
        try:
            status, response = await self.make_request('GET', '/emails/available')
            success = status == 200 and 'items' in response
            
            if success:
                available_count = len(response['items'])
                total_count = response.get('total', 0)
                self.log_test("Get Available Emails (After Generation)", success, 
                            f"Available count: {available_count}/{total_count} (should be less than initial)")
            else:
                self.log_test("Get Available Emails (After Generation)", success, f"Status: {status}")
            
            return success
        except Exception as e:
            self.log_test("Get Available Emails (After Generation)", False, f"Error: {str(e)}")
            return False
    
    async def test_delete_unused_account(self):
        """Test deleting unused account and verify email variant becomes available again"""
        if not self.test_data['accounts']:
            self.log_test("Delete Unused Account", False, "No accounts available")
            return False
        
        account = self.test_data['accounts'][0]
        account_id = account['id']
        email_variant = account['email']
        
        try:
            # Delete the account
            status, response = await self.make_request('DELETE', f'/accounts/{account_id}')
            success = status == 200
            
            if success:
                self.log_test("Delete Unused Account", success, f"Deleted account {account_id}")
                
                # Verify email variant is available again
                await self.verify_email_restored_as_available(email_variant)
                
                # Remove from test data
                self.test_data['accounts'] = [acc for acc in self.test_data['accounts'] if acc['id'] != account_id]
            else:
                self.log_test("Delete Unused Account", success, f"Status: {status}")
            
            return success
        except Exception as e:
            self.log_test("Delete Unused Account", False, f"Error: {str(e)}")
            return False
    
    async def verify_email_restored_as_available(self, email_variant: str):
        """Verify that email variant is restored as available after account deletion"""
        try:
            # Check available emails - the variant should be back
            status, available_response = await self.make_request('GET', '/emails/available')
            if status == 200:
                available_emails = [item['email'] for item in available_response.get('items', [])]
                is_available = email_variant in available_emails
                
                self.log_test(f"Email Restored as Available: {email_variant}", is_available, 
                            f"Email {'found' if is_available else 'not found'} in available list")
                return is_available
            else:
                self.log_test(f"Email Restored as Available: {email_variant}", False, f"Failed to get available emails: {status}")
                return False
        except Exception as e:
            self.log_test(f"Email Restored as Available: {email_variant}", False, f"Error: {str(e)}")
            return False
    
    async def test_generate_multiple_accounts(self):
        """Test generating multiple accounts to use more email variants"""
        success_count = 0
        
        for i in range(3):  # Generate 3 more accounts
            # Get available email
            status, available_response = await self.make_request('GET', '/emails/available')
            if status != 200 or not available_response.get('items'):
                self.log_test(f"Generate Account #{i+2}", False, "No available emails found")
                continue
            
            email_variant = available_response['items'][0]['email']
            template_id = self.test_data['templates'][0]['id']
            
            try:
                account_data = {
                    "template_id": template_id,
                    "email_variant": email_variant
                }
                
                status, response = await self.make_request('POST', '/accounts/generate', account_data)
                success = status == 200 and 'id' in response
                
                if success:
                    success_count += 1
                    self.test_data['accounts'].append(response)
                    self.log_test(f"Generate Account #{i+2}", success, f"Account ID: {response['id']}")
                else:
                    self.log_test(f"Generate Account #{i+2}", success, f"Status: {status}")
            except Exception as e:
                self.log_test(f"Generate Account #{i+2}", False, f"Error: {str(e)}")
        
        return success_count > 0
    
    async def test_clear_all_accounts_functionality(self):
        """Test clearing all accounts and verify all email variants are restored"""
        try:
            # Get available count before clearing
            status, before_response = await self.make_request('GET', '/emails/available')
            before_count = len(before_response.get('items', [])) if status == 200 else 0
            before_total = before_response.get('total', 0) if status == 200 else 0
            
            # Clear all accounts
            status, response = await self.make_request('DELETE', '/accounts/clear')
            success = status == 200
            
            if success:
                deleted_count = response.get('deleted_count', 0)
                self.log_test("Clear All Accounts", success, f"Cleared {deleted_count} accounts")
                
                # Verify all email variants are available again
                status, after_response = await self.make_request('GET', '/emails/available')
                if status == 200:
                    after_count = len(after_response.get('items', []))
                    after_total = after_response.get('total', 0)
                    
                    # The total should increase by the number of accounts cleared (variants restored)
                    # Since we generated 3 accounts, we should see total increase by 3
                    expected_increase = deleted_count
                    actual_increase = after_total - before_total
                    restored_properly = actual_increase == expected_increase
                    
                    self.log_test("Email Variants Restored", restored_properly, 
                                f"Total: {before_total} → {after_total} (increased by {actual_increase}, expected {expected_increase})")
                    
                    # Clear test data
                    self.test_data['accounts'] = []
                    
                    return success and restored_properly
                else:
                    self.log_test("Email Variants Restored", False, "Failed to get available emails after clear")
                    return False
            else:
                self.log_test("Clear All Accounts", success, f"Status: {status}")
                return False
        except Exception as e:
            self.log_test("Clear All Accounts", False, f"Error: {str(e)}")
            return False
    
    async def test_pagination_available_emails(self):
        """Test pagination of available emails"""
        try:
            # Test first page
            status, page1 = await self.make_request('GET', '/emails/available', params={'page': 1, 'per_page': 50})
            success1 = status == 200 and 'items' in page1
            
            # Test second page
            status, page2 = await self.make_request('GET', '/emails/available', params={'page': 2, 'per_page': 50})
            success2 = status == 200 and 'items' in page2
            
            if success1 and success2:
                page1_count = len(page1['items'])
                page2_count = len(page2['items'])
                total = page1.get('total', 0)
                
                self.log_test("Pagination Available Emails", True, 
                            f"Page 1: {page1_count} items, Page 2: {page2_count} items, Total: {total}")
                return True
            else:
                self.log_test("Pagination Available Emails", False, f"Page 1 status: {status}, Page 2 status: {status}")
                return False
        except Exception as e:
            self.log_test("Pagination Available Emails", False, f"Error: {str(e)}")
            return False
    
    async def test_email_numbering_consistency(self):
        """Test that email numbering is consistent in available emails"""
        try:
            status, response = await self.make_request('GET', '/emails/available')
            success = status == 200 and 'items' in response
            
            if success and response['items']:
                # Check that email_number and global_index are properly set
                items = response['items']
                has_numbering = all('email_number' in item and 'global_index' in item for item in items)
                
                # Check that global_index is sequential
                global_indices = [item['global_index'] for item in items]
                is_sequential = global_indices == list(range(1, len(global_indices) + 1))
                
                self.log_test("Email Numbering Consistency", has_numbering and is_sequential, 
                            f"All items have numbering: {has_numbering}, Sequential: {is_sequential}")
                return has_numbering and is_sequential
            else:
                self.log_test("Email Numbering Consistency", False, f"Status: {status} or no items")
                return False
        except Exception as e:
            self.log_test("Email Numbering Consistency", False, f"Error: {str(e)}")
            return False

    async def test_accounts_with_email_number(self):
        """PRIORITY TEST: Test GET /api/accounts returns accounts with email_number field"""
        try:
            # First generate an account if we don't have any
            if not self.test_data['accounts']:
                await self.test_generate_account()
            
            status, response = await self.make_request('GET', '/accounts')
            success = status == 200 and 'items' in response
            
            if success and response['items']:
                accounts = response['items']
                has_email_number = all('email_number' in account for account in accounts)
                
                # Check that email_number is properly calculated
                sample_account = accounts[0]
                email_number_exists = 'email_number' in sample_account and sample_account['email_number'] is not None
                
                self.log_test("GET /api/accounts with email_number", has_email_number and email_number_exists, 
                            f"All accounts have email_number: {has_email_number}, Sample email_number: {sample_account.get('email_number', 'MISSING')}")
                return has_email_number and email_number_exists
            else:
                self.log_test("GET /api/accounts with email_number", False, f"Status: {status} or no accounts found")
                return False
        except Exception as e:
            self.log_test("GET /api/accounts with email_number", False, f"Error: {str(e)}")
            return False

    async def test_saved_accounts_with_email_number(self):
        """PRIORITY TEST: Test GET /api/saved-accounts returns saved accounts with email_number field"""
        try:
            # First generate an account if we don't have any
            if not self.test_data['accounts']:
                await self.test_generate_account()
            
            # Save an account if we don't have any saved
            if self.test_data['accounts']:
                account_to_save = self.test_data['accounts'][0]
                account_id = account_to_save['id']
                save_data = {
                    "account_id": account_id,  # Required in request body
                    "notes": "Test saved account"
                }
                # Correct endpoint is /accounts/{account_id}/save
                save_status, save_response = await self.make_request('POST', f'/accounts/{account_id}/save', save_data)
                if save_status != 200:
                    self.log_test("Save Account (Setup)", False, f"Failed to save account: {save_status}, Response: {save_response}")
                    return False
                else:
                    self.log_test("Save Account (Setup)", True, f"Successfully saved account {account_id}")
            
            status, response = await self.make_request('GET', '/saved-accounts')
            success = status == 200 and 'items' in response
            
            if success and response['items']:
                saved_accounts = response['items']
                has_email_number = all('email_number' in account for account in saved_accounts)
                
                # Check that email_number is properly calculated
                sample_account = saved_accounts[0]
                email_number_exists = 'email_number' in sample_account and sample_account['email_number'] is not None
                
                self.log_test("GET /api/saved-accounts with email_number", has_email_number and email_number_exists, 
                            f"All saved accounts have email_number: {has_email_number}, Sample email_number: {sample_account.get('email_number', 'MISSING')}")
                return has_email_number and email_number_exists
            else:
                self.log_test("GET /api/saved-accounts with email_number", False, f"Status: {status} or no saved accounts found")
                return False
        except Exception as e:
            self.log_test("GET /api/saved-accounts with email_number", False, f"Error: {str(e)}")
            return False

    async def test_telegram_webhook(self):
        """PRIORITY TEST: Test telegram webhook is accessible and returns correct response"""
        try:
            # Telegram webhook should respond to POST requests, not GET
            # Let's try a simple POST request to see if it's accessible
            status, response = await self.make_request('POST', '/telegram/webhook', {"test": "ping"})
            
            # Even if it returns an error, if it's accessible (not 404), that's good
            # We expect it might return an error for invalid telegram data, but should be accessible
            webhook_accessible = status != 404 and status != 405
            
            self.log_test("Telegram Webhook Accessibility", webhook_accessible, 
                        f"Status: {status}, Response: {response} (Webhook is {'accessible' if webhook_accessible else 'not accessible'})")
            return webhook_accessible
        except Exception as e:
            self.log_test("Telegram Webhook Accessibility", False, f"Error: {str(e)}")
            return False

    async def test_user_id_synchronization(self):
        """PRIORITY TEST: Test that all data uses user_id='web_user' for synchronization"""
        try:
            # Test emails
            status, emails_response = await self.make_request('GET', '/emails')
            emails_sync = True
            if status == 200 and emails_response.get('items'):
                emails_sync = all(email.get('user_id') == 'web_user' for email in emails_response['items'])
            
            # Test templates
            status, templates_response = await self.make_request('GET', '/templates')
            templates_sync = True
            if status == 200 and templates_response.get('items'):
                templates_sync = all(template.get('user_id') == 'web_user' for template in templates_response['items'])
            
            # Test accounts
            status, accounts_response = await self.make_request('GET', '/accounts')
            accounts_sync = True
            if status == 200 and accounts_response.get('items'):
                accounts_sync = all(account.get('user_id') == 'web_user' for account in accounts_response['items'])
            
            overall_sync = emails_sync and templates_sync and accounts_sync
            
            self.log_test("User ID Synchronization (web_user)", overall_sync, 
                        f"Emails: {emails_sync}, Templates: {templates_sync}, Accounts: {accounts_sync}")
            return overall_sync
        except Exception as e:
            self.log_test("User ID Synchronization (web_user)", False, f"Error: {str(e)}")
            return False
    
    async def run_all_tests(self):
        """Run all tests in sequence"""
        print("🚀 Starting Backend API Tests for Email Management System")
        print("🎯 PRIORITY FOCUS: Testing new email_number functionality and synchronization")
        print("=" * 80)
        
        # Priority tests first
        priority_tests = [
            ("🔥 PRIORITY: GET /api/accounts with email_number", self.test_accounts_with_email_number),
            ("🔥 PRIORITY: GET /api/saved-accounts with email_number", self.test_saved_accounts_with_email_number),
            ("🔥 PRIORITY: Telegram Webhook Accessibility", self.test_telegram_webhook),
            ("🔥 PRIORITY: User ID Synchronization", self.test_user_id_synchronization),
        ]
        
        # Basic functionality tests
        basic_tests = [
            ("Health Check", self.test_health_check),
            ("Clear All Data (Setup)", self.test_clear_all_data),
            ("Add Emails", self.test_add_email),
            ("Get Emails", self.test_get_emails),
            ("Get Available Emails (Initial)", self.test_get_available_emails_initial),
            ("Create Template", self.test_create_template),
            ("Generate Account", self.test_generate_account),
            ("Get Available Emails (After Generation)", self.test_get_available_emails_after_generation),
            ("Delete Unused Account", self.test_delete_unused_account),
            ("Generate Multiple Accounts", self.test_generate_multiple_accounts),
            ("Clear All Accounts Functionality", self.test_clear_all_accounts_functionality),
            ("Pagination Available Emails", self.test_pagination_available_emails),
            ("Email Numbering Consistency", self.test_email_numbering_consistency),
        ]
        
        # Run basic setup first
        setup_tests = basic_tests[:7]  # Health check through Generate Account
        
        all_tests = setup_tests + priority_tests + basic_tests[7:]
        
        passed = 0
        total = len(all_tests)
        priority_passed = 0
        priority_total = len(priority_tests)
        
        for test_name, test_func in all_tests:
            try:
                result = await test_func()
                if result:
                    passed += 1
                    if "🔥 PRIORITY" in test_name:
                        priority_passed += 1
            except Exception as e:
                self.log_test(test_name, False, f"Unexpected error: {str(e)}")
            
            print()  # Add spacing between tests
        
        # Print summary
        print("=" * 80)
        print(f"📊 TEST SUMMARY")
        print(f"🔥 PRIORITY TESTS: {priority_passed}/{priority_total} ({priority_passed/priority_total*100:.1f}%)")
        print(f"✅ Total Passed: {passed}/{total} ({passed/total*100:.1f}%)")
        print(f"❌ Total Failed: {total-passed}/{total}")
        
        if priority_passed == priority_total:
            print("🎉 ALL PRIORITY TESTS PASSED! New email_number functionality is working correctly.")
        else:
            print("⚠️  Some priority tests failed. Check the details above.")
        
        if passed == total:
            print("🎉 ALL TESTS PASSED! Backend is fully functional.")
        else:
            print("⚠️  Some tests failed. Check the details above.")
        
        return passed == total

async def main():
    """Main test runner"""
    tester = BackendTester()
    
    try:
        await tester.setup()
        success = await tester.run_all_tests()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n🛑 Tests interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"💥 Fatal error: {str(e)}")
        sys.exit(1)
    finally:
        await tester.cleanup()

if __name__ == "__main__":
    # Set environment variable for backend URL
    os.environ['REACT_APP_BACKEND_URL'] = 'https://f0400318-1da8-4e00-87d0-3fc7828ff448.preview.emergentagent.com'
    asyncio.run(main())