import React, { useState, useEffect } from "react";
import "./App.css";
import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [emails, setEmails] = useState([]);
  const [availableEmails, setAvailableEmails] = useState([]);
  const [templates, setTemplates] = useState([]);
  const [accounts, setAccounts] = useState([]);
  const [savedAccounts, setSavedAccounts] = useState([]);
  const [activeTab, setActiveTab] = useState('accounts');
  const [newEmail, setNewEmail] = useState('');
  const [emailSettings, setEmailSettings] = useState({
    email: '',
    provider: 'outlook',
    appPassword: ''
  });
  const [connectedEmailSettings, setConnectedEmailSettings] = useState([]);

  // Pagination states
  const [emailsPagination, setEmailsPagination] = useState({ page: 1, total_pages: 1 });
  const [availableEmailsPagination, setAvailableEmailsPagination] = useState({ page: 1, total_pages: 1 });
  const [templatesPagination, setTemplatesPagination] = useState({ page: 1, total_pages: 1 });
  const [accountsPagination, setAccountsPagination] = useState({ page: 1, total_pages: 1 });
  const [savedAccountsPagination, setSavedAccountsPagination] = useState({ page: 1, total_pages: 1 });

  // Template builder state
  const [templateBuilder, setTemplateBuilder] = useState({
    name: '',
    fields: [],
    showBuilder: false
  });

  // Copy button states
  const [copyStates, setCopyStates] = useState({});
  const [codeSearchStates, setCodeSearchStates] = useState({});
  const [deleteStates, setDeleteStates] = useState({}); // Состояние кнопок удаления
  const [deleteSavedStates, setDeleteSavedStates] = useState({}); // Состояние кнопок удаления сохраненных аккаунтов
  const [deleteEmailStates, setDeleteEmailStates] = useState({}); // Состояние кнопок удаления email адресов
  const [saveAccountStates, setSaveAccountStates] = useState({}); // Состояние кнопок сохранения аккаунтов
  const [emailResults, setEmailResults] = useState({}); // Результаты поиска писем по аккаунтам // Состояние поиска кодов для каждой кнопки

  // Fetch data with pagination
  const fetchAvailableEmails = async (page = 1) => {
    try {
      const response = await axios.get(`${API}/emails/available?page=${page}&per_page=100`);
      setAvailableEmails(response.data.items);
      setAvailableEmailsPagination({
        page: response.data.page,
        total_pages: response.data.total_pages,
        total: response.data.total
      });
    } catch (error) {
      console.error('Error fetching available emails:', error);
    }
  };

  const fetchEmails = async (page = 1) => {
    try {
      const response = await axios.get(`${API}/emails?page=${page}&per_page=100`);
      setEmails(response.data.items);
      setEmailsPagination({
        page: response.data.page,
        total_pages: response.data.total_pages,
        total: response.data.total
      });
    } catch (error) {
      console.error('Error fetching emails:', error);
    }
  };

  const fetchTemplates = async (page = 1) => {
    try {
      const response = await axios.get(`${API}/templates?page=${page}&per_page=30`);
      setTemplates(response.data.items);
      setTemplatesPagination({
        page: response.data.page,
        total_pages: response.data.total_pages,
        total: response.data.total
      });
    } catch (error) {
      console.error('Error fetching templates:', error);
    }
  };

  const fetchAccounts = async (page = 1) => {
    try {
      const response = await axios.get(`${API}/accounts?page=${page}&per_page=100`);
      setAccounts(response.data.items);
      setAccountsPagination({
        page: response.data.page,
        total_pages: response.data.total_pages,
        total: response.data.total
      });
    } catch (error) {
      console.error('Error fetching accounts:', error);
    }
  };

  const fetchSavedAccounts = async (page = 1) => {
    try {
      const response = await axios.get(`${API}/saved-accounts?page=${page}&per_page=100`);
      setSavedAccounts(response.data.items);
      setSavedAccountsPagination({
        page: response.data.page,
        total_pages: response.data.total_pages,
        total: response.data.total
      });
    } catch (error) {
      console.error('Error fetching saved accounts:', error);
    }
  };

  const fetchEmailSettings = async () => {
    try {
      const response = await axios.get(`${API}/email-settings`);
      setConnectedEmailSettings(response.data.settings);
    } catch (error) {
      console.error('Error fetching email settings:', error);
    }
  };

  useEffect(() => {
    fetchEmails();
    fetchAvailableEmails();
    fetchTemplates();
    fetchAccounts();
    fetchSavedAccounts();
    fetchEmailSettings();
  }, []);

  // Add email
  const handleAddEmail = async (e) => {
    e.preventDefault();
    try {
      const response = await axios.post(`${API}/emails`, { email: newEmail });
      setNewEmail('');
      fetchEmails();
      fetchAvailableEmails(); // Refresh available emails as well
      
      if (response.data.error) {
        alert(response.data.error);
      } else {
        alert('Email добавлен успешно!');
      }
    } catch (error) {
      console.error('Error adding email:', error);
      alert('Ошибка при добавлении email');
    }
  };

  // Template builder functions
  // Add field to template builder
  const addFieldToTemplate = (fieldType) => {
    const defaultNames = {
      'username': 'username',
      'password': 'password',
      'phone': 'phone',
      'name': 'first_name',
      'address': 'address',
      'country': 'country',
      'city': 'city',
      'zip': 'zip_code',
      'static': 'custom_field'
    };

    const newField = {
      id: Date.now(),
      field_name: defaultNames[fieldType] || fieldType,
      field_type: fieldType,
      static_value: fieldType === 'static' ? '' : undefined,
      length: fieldType === 'password' ? 12 : undefined,
      pattern: fieldType === 'phone' ? '08xxxxxxxx' : undefined
    };
    
    setTemplateBuilder(prev => ({
      ...prev,
      fields: [...prev.fields, newField]
    }));
  };

  const updateField = (fieldId, updates) => {
    setTemplateBuilder(prev => ({
      ...prev,
      fields: prev.fields.map(field =>
        field.id === fieldId ? { ...field, ...updates } : field
      )
    }));
  };

  const removeField = (fieldId) => {
    setTemplateBuilder(prev => ({
      ...prev,
      fields: prev.fields.filter(field => field.id !== fieldId)
    }));
  };

  const saveTemplate = async () => {
    if (!templateBuilder.name.trim()) {
      alert('Введите название шаблона');
      return;
    }

    if (templateBuilder.fields.length === 0) {
      alert('Добавьте хотя бы одно поле');
      return;
    }

    try {
      const fields = templateBuilder.fields.map(({ id, ...field }) => field);
      await axios.post(`${API}/templates/simple`, {
        name: templateBuilder.name,
        fields: fields
      });

      setTemplateBuilder({ name: '', fields: [], showBuilder: false });
      fetchTemplates();
    } catch (error) {
      console.error('Error creating template:', error);
      alert('Ошибка при создании шаблона');
    }
  };

  // Delete account
  const deleteAccount = async (accountId) => {
    if (window.confirm('Вы уверены, что хотите удалить этот аккаунт?')) {
      try {
        // Устанавливаем состояние "Удаляется..."
        setDeleteStates(prev => ({ ...prev, [accountId]: 'deleting' }));
        
        await axios.delete(`${API}/accounts/${accountId}`);
        
        // Устанавливаем состояние "Удалено✅"
        setDeleteStates(prev => ({ ...prev, [accountId]: 'deleted' }));
        
        fetchAccounts();
        fetchAvailableEmails(); // Refresh available emails after deletion
        
        // Возвращаем в исходное состояние через 2 секунды
        setTimeout(() => {
          setDeleteStates(prev => ({ ...prev, [accountId]: null }));
        }, 2000);
      } catch (error) {
        console.error('Error deleting account:', error);
        // При ошибке сразу возвращаем в исходное состояние
        setDeleteStates(prev => ({ ...prev, [accountId]: null }));
      }
    }
  };

  // Copy text to clipboard
  const copyToClipboard = (text, buttonId = 'default') => {
    navigator.clipboard.writeText(text);
    
    // Set copied state for this specific button
    setCopyStates(prev => ({ ...prev, [buttonId]: true }));
    
    // Reset after 2 seconds
    setTimeout(() => {
      setCopyStates(prev => ({ ...prev, [buttonId]: false }));
    }, 2000);
  };

  // Toggle account used status
  const toggleAccountUsed = async (accountId) => {
    try {
      await axios.put(`${API}/accounts/${accountId}/toggle-used`);
      fetchAccounts();
    } catch (error) {
      console.error('Error toggling account status:', error);
      alert('Ошибка при изменении статуса аккаунта');
    }
  };

  // Delete template
  const deleteTemplate = async (templateId) => {
    if (window.confirm('Вы уверены, что хотите удалить этот шаблон?')) {
      try {
        await axios.delete(`${API}/templates/${templateId}`);
        fetchTemplates();
        alert('Шаблон удален успешно!');
      } catch (error) {
        console.error('Error deleting template:', error);
        alert('Ошибка при удалении шаблона');
      }
    }
  };

  // Generate account
  const generateAccount = async (templateId, emailVariant) => {
    try {
      await axios.post(`${API}/accounts/generate`, {
        template_id: templateId,
        email_variant: emailVariant
      });
      fetchAccounts();
      fetchAvailableEmails(); // Refresh available emails after generation
    } catch (error) {
      console.error('Error generating account:', error);
    }
  };

  // Add email settings
  const handleAddEmailSettings = async (e) => {
    e.preventDefault();
    try {
      await axios.post(`${API}/email-settings`, {
        email: emailSettings.email,
        provider: emailSettings.provider,
        app_password: emailSettings.appPassword
      });
      alert('Настройки почты добавлены!');
      setEmailSettings({ email: '', provider: 'outlook', appPassword: '' });
      fetchEmailSettings(); // Refresh the list
    } catch (error) {
      console.error('Error adding email settings:', error);
      alert('Ошибка при добавлении настроек');
    }
  };

  // Pagination state for email variants
  const [emailVariantsPagination, setEmailVariantsPagination] = useState({});

  // Function to get variants page
  const getVariantsPage = (emailId, page = 1, perPage = 100) => {
    const emailData = emails.find(e => e.id === emailId);
    if (!emailData) return { variants: [], total: 0, pages: 0 };
    
    const start = (page - 1) * perPage;
    const end = start + perPage;
    const variants = emailData.variants.slice(start, end);
    const total = emailData.variants.length;
    const pages = Math.ceil(total / perPage);
    
    return { variants, total, pages, current: page };
  };

  // Initialize variants pagination
  const initVariantsPagination = (emailId) => {
    if (!emailVariantsPagination[emailId]) {
      setEmailVariantsPagination(prev => ({
        ...prev,
        [emailId]: 1
      }));
    }
  };

  // Delete email account
  const deleteEmail = async (emailId) => {
    if (window.confirm('Вы уверены, что хотите удалить этот email адрес?')) {
      try {
        // Устанавливаем состояние "Удаляется..."
        setDeleteEmailStates(prev => ({ ...prev, [emailId]: 'deleting' }));
        
        await axios.delete(`${API}/emails/${emailId}`);
        
        // Устанавливаем состояние "Удалено✅" на 2 секунды
        setDeleteEmailStates(prev => ({ ...prev, [emailId]: 'deleted' }));
        
        setTimeout(() => {
          setDeleteEmailStates(prev => ({ ...prev, [emailId]: undefined }));
          fetchEmails();
        }, 2000);
      } catch (error) {
        console.error('Error deleting email:', error);
        alert('Ошибка при удалении email адреса');
        setDeleteEmailStates(prev => ({ ...prev, [emailId]: undefined }));
      }
    }
  };

  // Extract base email without dots for Gmail
  const getBaseEmail = (email) => {
    if (!email.toLowerCase().includes('@gmail.com')) {
      return email; // Not Gmail, return as is
    }
    
    const [localPart, domain] = email.split('@');
    const baseLocalPart = localPart.replace(/\./g, ''); // Remove all dots
    return `${baseLocalPart}@${domain}`;
  };

  // Show toast notification
  const showToast = (message) => {
    // Create toast element
    const toast = document.createElement('div');
    toast.className = 'fixed top-4 right-4 bg-gray-800 text-white px-4 py-2 rounded shadow-lg z-50 transition-opacity';
    toast.textContent = message;
    document.body.appendChild(toast);
    
    // Remove after 3 seconds
    setTimeout(() => {
      toast.style.opacity = '0';
      setTimeout(() => document.body.removeChild(toast), 300);
    }, 3000);
  };

  // Progress bar component
  const ProgressBar = ({ progress, isActive }) => {
    if (!isActive) return null;
    
    return (
      <div className="mt-2 w-full bg-gray-200 rounded-full h-2">
        <div 
          className="bg-blue-600 h-2 rounded-full transition-all duration-500"
          style={{ width: `${progress}%` }}
        ></div>
      </div>
    );
  };

  // Get verification codes with automatic search and progress
  const getVerificationCodes = async (email, buttonId = 'default') => {
    const baseEmail = getBaseEmail(email);
    
    // Set loading state
    setCodeSearchStates(prev => ({ ...prev, [buttonId]: true }));
    
    try {
      let foundCodes = [];
      let foundLinks = [];
      let foundEmailContent = "";
      let attempts = 0;
      const maxAttempts = 15; // 30 seconds / 2 seconds = 15 attempts
      let progress = 0;
      
      const searchCodes = async () => {
        try {
          const response = await axios.post(`${API}/codes/get`, { 
            email: baseEmail,  // базовый email для настроек IMAP
            target_email: email  // email с точкой для поиска в письмах
          });
          
          // Обновляем переменные из ответа
          foundCodes = response.data.codes || [];
          foundLinks = response.data.links || [];
          foundEmailContent = response.data.email_content || "";
          
          // Проверяем что нашли что-то полезное
          if (foundCodes.length > 0 || foundLinks.length > 0 || foundEmailContent) {
            return true; // Found codes, links or email content
          }
          return false; // No codes/links yet
        } catch (error) {
          if (error.response?.status === 404) {
            throw new Error(`Настройки для ${baseEmail} не найдены. Добавьте настройки в разделе "Настройки"`);
          }
          throw error;
        }
      };
      
      // Update progress every 500ms
      const progressInterval = setInterval(() => {
        progress = Math.min((attempts / maxAttempts) * 100, 100);
        // Force re-render by updating a state variable
        setCodeSearchStates(prev => ({ ...prev, [`${buttonId}_progress`]: progress }));
      }, 500);
      
      // Search for codes every 2 seconds for up to 30 seconds
      const searchInterval = setInterval(async () => {
        attempts++;
        
        try {
          const found = await searchCodes();
          if (found) {
            clearInterval(searchInterval);
            clearInterval(progressInterval);
            setCodeSearchStates(prev => ({ 
              ...prev, 
              [buttonId]: false,
              [`${buttonId}_progress`]: 0
            }));
            
            // Save results to state for display in card
            setEmailResults(prev => ({
              ...prev,
              [email]: {
                codes: foundCodes,
                links: foundLinks,
                content: foundEmailContent,
                timestamp: new Date().toLocaleTimeString()
              }
            }));
            
            // Results will be shown in the card - no alert needed
            return;
          }
          
          if (attempts >= maxAttempts) {
            clearInterval(searchInterval);
            clearInterval(progressInterval);
            setCodeSearchStates(prev => ({ 
              ...prev, 
              [buttonId]: false,
              [`${buttonId}_progress`]: 0
            }));
            showToast('Новые коды и ссылки не найдены');
          }
        } catch (error) {
          clearInterval(searchInterval);
          clearInterval(progressInterval);
          setCodeSearchStates(prev => ({ 
            ...prev, 
            [buttonId]: false,
            [`${buttonId}_progress`]: 0
          }));
          alert(error.message || 'Ошибка при получении кодов');
        }
      }, 2000);
      
      // Initial search
      try {
        const found = await searchCodes();
        if (found) {
          clearInterval(searchInterval);
          clearInterval(progressInterval);
          setCodeSearchStates(prev => ({ 
            ...prev, 
            [buttonId]: false,
            [`${buttonId}_progress`]: 0
          }));
          
          // Save results to state for display in card
          setEmailResults(prev => ({
            ...prev,
            [email]: {
              codes: foundCodes,
              links: foundLinks,
              content: foundEmailContent,
              timestamp: new Date().toLocaleTimeString()
            }
          }));
          
          // Results will be shown in the card - no alert needed
        }
      } catch (error) {
        clearInterval(searchInterval);
        clearInterval(progressInterval);
        setCodeSearchStates(prev => ({ 
          ...prev, 
          [buttonId]: false,
          [`${buttonId}_progress`]: 0
        }));
        alert(error.message || 'Ошибка при получении кодов');
      }
      
    } catch (error) {
      setCodeSearchStates(prev => ({ 
        ...prev, 
        [buttonId]: false,
        [`${buttonId}_progress`]: 0
      }));
      console.error('Error getting codes:', error);
      alert('Ошибка при получении кодов');
    }
  };

  // Clear all accounts
  const clearAllAccounts = async () => {
    const confirmed = window.confirm(
      'Вы уверены, что хотите удалить ВСЕ сгенерированные аккаунты?\n\n' +
      'Это действие нельзя отменить!'
    );
    
    if (!confirmed) return;
    
    // Double confirmation for safety
    const doubleConfirmed = window.confirm(
      'ПОСЛЕДНЕЕ ПРЕДУПРЕЖДЕНИЕ!\n\n' +
      'Все сгенерированные аккаунты будут безвозвратно удалены.\n\n' +
      'Нажмите OK для подтверждения удаления.'
    );
    
    if (!doubleConfirmed) return;
    
    try {
      const response = await axios.delete(`${API}/accounts/clear`);
      
      if (response.data.deleted_count > 0) {
        alert(`Успешно удалено ${response.data.deleted_count} аккаунтов и восстановлены все email адреса`);
      } else {
        alert('Нет аккаунтов для удаления');
      }
      
      // Refresh the accounts list and available emails
      fetchAccounts();
      fetchAvailableEmails();
    } catch (error) {
      console.error('Error clearing accounts:', error);
      alert('Ошибка при удалении аккаунтов');
    }
  };

  // Save account to saved accounts table
  const saveAccount = async (accountId, notes = '') => {
    try {
      // Find the account in the current accounts list
      const account = accounts.find(acc => acc.id === accountId);
      if (!account) {
        alert('Аккаунт не найден');
        return;
      }
      
      // Устанавливаем состояние "Сохраняется..."
      setSaveAccountStates(prev => ({ ...prev, [accountId]: 'saving' }));
      
      // Get email results for this account if available
      const accountEmailResults = emailResults[account.email] || null;
      
      console.log('Saving account:', accountId);
      console.log('Account email:', account.email);
      console.log('Email results found:', accountEmailResults);
      
      // Prepare payload with account data and email results
      const payload = {
        account_id: accountId,
        notes,
        email_results: accountEmailResults ? {
          codes: accountEmailResults.codes || [],
          links: accountEmailResults.links || [],
          content: accountEmailResults.content || '',
          timestamp: accountEmailResults.timestamp || ''
        } : null
      };
      
      console.log('Payload being sent:', payload);
      
      await axios.post(`${API}/accounts/${accountId}/save`, payload);
      
      // Устанавливаем состояние "Сохранено!✅" на 2 секунды
      setSaveAccountStates(prev => ({ ...prev, [accountId]: 'saved' }));
      
      setTimeout(() => {
        setSaveAccountStates(prev => ({ ...prev, [accountId]: undefined }));
        fetchSavedAccounts();
      }, 2000);
    } catch (error) {
      console.error('Error saving account:', error);
      if (error.response?.data?.detail === 'Account already saved') {
        alert('Аккаунт уже сохранен в таблице');
      } else {
        alert('Ошибка при сохранении аккаунта');
      }
      setSaveAccountStates(prev => ({ ...prev, [accountId]: undefined }));
    }
  };

  // Delete saved account
  const deleteSavedAccount = async (savedAccountId) => {
    if (window.confirm('Вы уверены, что хотите удалить этот сохраненный аккаунт?')) {
      try {
        // Устанавливаем состояние "Удаляется..."
        setDeleteSavedStates(prev => ({ ...prev, [savedAccountId]: 'deleting' }));
        
        await axios.delete(`${API}/saved-accounts/${savedAccountId}`);
        
        // Устанавливаем состояние "Удалено✅"
        setDeleteSavedStates(prev => ({ ...prev, [savedAccountId]: 'deleted' }));
        
        fetchSavedAccounts();
        
        // Возвращаем в исходное состояние через 2 секунды
        setTimeout(() => {
          setDeleteSavedStates(prev => ({ ...prev, [savedAccountId]: null }));
        }, 2000);
      } catch (error) {
        console.error('Error deleting saved account:', error);
        // При ошибке сразу возвращаем в исходное состояние
        setDeleteSavedStates(prev => ({ ...prev, [savedAccountId]: null }));
      }
    }
  };

  // Export data
  const exportData = async (format) => {
    try {
      const response = await axios.get(`${API}/export/${format}`);
      const blob = new Blob([format === 'csv' ? response.data.csv_data : JSON.stringify(response.data.accounts, null, 2)], 
        { type: format === 'csv' ? 'text/csv' : 'application/json' });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `accounts.${format}`;
      a.click();
    } catch (error) {
      console.error('Error exporting data:', error);
    }
  };

  // Copy Button Component
  const CopyButton = ({ text, buttonId, className = "text-xs text-blue-400 hover:text-blue-300", children = "📋 Копировать" }) => {
    const isActive = copyStates[buttonId];
    return (
      <button
        onClick={() => copyToClipboard(text, buttonId)}
        className={className}
        disabled={isActive}
      >
        {isActive ? '✅ Скопировано!' : children}
      </button>
    );
  };

  // Pagination component
  const Pagination = ({ pagination, onPageChange }) => {
    if (pagination.total_pages <= 1) return null;

    return (
      <div className="flex justify-center items-center mt-4 space-x-2">
        <button
          onClick={() => onPageChange(pagination.page - 1)}
          disabled={pagination.page === 1}
          className="px-3 py-1 bg-gray-600 hover:bg-gray-500 disabled:bg-gray-800 disabled:cursor-not-allowed rounded"
        >
          ← Назад
        </button>
        
        <span className="px-4 py-1 bg-gray-700 rounded">
          Страница {pagination.page} из {pagination.total_pages}
        </span>
        
        <button
          onClick={() => onPageChange(pagination.page + 1)}
          disabled={pagination.page === pagination.total_pages}
          className="px-3 py-1 bg-gray-600 hover:bg-gray-500 disabled:bg-gray-800 disabled:cursor-not-allowed rounded"
        >
          Вперед →
        </button>
      </div>
    );
  };

  return (
    <div className="min-h-screen bg-gray-900 text-white">
      {/* Header */}
      <header className="bg-gray-800 p-4 shadow-lg">
        <div className="container mx-auto">
          <h1 className="text-2xl font-bold text-blue-400">🤖 Генератор мультиаккаунтов</h1>
          <p className="text-gray-300 mt-1">Создание и управление множественными аккаунтами</p>
        </div>
      </header>

      <div className="container mx-auto p-4">
        {/* Navigation Tabs */}
        <div className="flex flex-wrap mb-6 border-b border-gray-700">
          {[
            { id: 'accounts', name: '👤 Аккаунты', icon: '👤' },
            { id: 'emails', name: '📧 Email адреса', icon: '📧' },
            { id: 'templates', name: '⚙️ Шаблоны', icon: '⚙️' },
            { id: 'saved', name: '💾 Сохраненные', icon: '💾' },
            { id: 'settings', name: '🔧 Настройки', icon: '🔧' }
          ].map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`px-4 py-2 mr-2 mb-2 rounded-t-lg transition-colors ${
                activeTab === tab.id 
                  ? 'bg-blue-600 text-white border-b-2 border-blue-400' 
                  : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
              }`}
            >
              {tab.name}
            </button>
          ))}
        </div>

        {/* Email Management Tab */}
        {activeTab === 'emails' && (
          <div className="space-y-6">
            <div className="bg-gray-800 p-6 rounded-lg">
              <h2 className="text-xl font-semibold mb-4 text-blue-400">➕ Добавить Email</h2>
              <form onSubmit={handleAddEmail} className="flex gap-3">
                <input
                  type="email"
                  value={newEmail}
                  onChange={(e) => setNewEmail(e.target.value)}
                  placeholder="example@gmail.com"
                  className="flex-1 px-4 py-2 bg-gray-700 border border-gray-600 rounded focus:border-blue-500 focus:outline-none"
                  required
                />
                <button 
                  type="submit"
                  className="px-6 py-2 bg-blue-600 hover:bg-blue-700 rounded transition-colors"
                >
                  Добавить
                </button>
              </form>
            </div>

            <div className="bg-gray-800 p-6 rounded-lg">
              <div className="flex justify-between items-center mb-4">
                <h2 className="text-xl font-semibold text-green-400">📋 Список Email адресов</h2>
                {emailsPagination.total > 0 && (
                  <span className="text-sm text-gray-400">
                    Всего: {emailsPagination.total}
                  </span>
                )}
              </div>

              {emails.length === 0 ? (
                <p className="text-gray-400">Нет добавленных email адресов</p>
              ) : (
                <>
                  <div className="space-y-4">
                    {emails.map((emailData, index) => {
                      const emailId = emailData.id;
                      initVariantsPagination(emailId);
                      const currentPage = emailVariantsPagination[emailId] || 1;
                      const variantsPag = getVariantsPage(emailId, currentPage);
                      const globalIndex = (emailsPagination.page - 1) * 100 + index + 1;
                      
                      return (
                        <div key={index} className="border border-gray-700 rounded p-4">
                          <div className="flex justify-between items-start mb-2">
                            <h3 className="font-semibold text-blue-300 flex items-center gap-2">
                              <span className="bg-blue-600 text-white px-2 py-1 rounded text-sm">#{globalIndex}</span>
                              📧 {emailData.base_email}
                            </h3>
                            <button
                              onClick={() => deleteEmail(emailData.id)}
                              className={`px-3 py-1 rounded text-sm ${
                                deleteEmailStates[emailData.id] === 'deleted' 
                                  ? 'bg-green-600 hover:bg-green-700' 
                                  : deleteEmailStates[emailData.id] === 'deleting'
                                  ? 'bg-gray-600 cursor-not-allowed'
                                  : 'bg-red-600 hover:bg-red-700'
                              }`}
                              disabled={deleteEmailStates[emailData.id] === 'deleting'}
                            >
                              {deleteEmailStates[emailData.id] === 'deleted' 
                                ? 'Удалено✅' 
                                : deleteEmailStates[emailData.id] === 'deleting' 
                                ? 'Удаляется...' 
                                : '🗑️ Удалить'
                              }
                            </button>
                          </div>
                          <p className="text-sm text-gray-400 mb-2">
                            Создано: {new Date(emailData.created_at).toLocaleString()}
                          </p>
                          <div className="text-sm text-gray-300 mb-2 flex gap-4">
                            <span>Всего вариантов: <strong className="text-green-400">{emailData.variants.length}</strong></span>
                            <span>Использовано: <strong className="text-red-400">{emailData.used_variants?.length || 0}</strong></span>
                            <span>Доступно: <strong className="text-blue-400">{emailData.variants.length - (emailData.used_variants?.length || 0)}</strong></span>
                          </div>
                          <div className="bg-gray-700 p-3 rounded">
                            <div className="flex justify-between items-center mb-2">
                              <p className="text-sm text-gray-300">
                                Варианты с точками (стр. {variantsPag.current} из {variantsPag.pages}):
                              </p>
                              {variantsPag.pages > 1 && (
                                <div className="flex gap-1">
                                  <button
                                    onClick={() => setEmailVariantsPagination(prev => ({
                                      ...prev,
                                      [emailId]: Math.max(1, (prev[emailId] || 1) - 1)
                                    }))}
                                    disabled={variantsPag.current <= 1}
                                    className="px-2 py-1 bg-gray-600 hover:bg-gray-500 disabled:opacity-50 rounded text-xs"
                                  >
                                    ←
                                  </button>
                                  <span className="px-2 py-1 bg-gray-800 rounded text-xs">
                                    {variantsPag.current}/{variantsPag.pages}
                                  </span>
                                  <button
                                    onClick={() => setEmailVariantsPagination(prev => ({
                                      ...prev,
                                      [emailId]: Math.min(variantsPag.pages, (prev[emailId] || 1) + 1)
                                    }))}
                                    disabled={variantsPag.current >= variantsPag.pages}
                                    className="px-2 py-1 bg-gray-600 hover:bg-gray-500 disabled:opacity-50 rounded text-xs"
                                  >
                                    →
                                  </button>
                                </div>
                              )}
                            </div>
                            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-2 max-h-80 overflow-y-auto">
                              {variantsPag.variants.map((variant, idx) => {
                                const isUsed = emailData.used_variants?.includes(variant);
                                const variantIndex = (variantsPag.current - 1) * 100 + idx + 1;
                                return (
                                  <div 
                                    key={idx}
                                    className={`px-3 py-1 rounded text-sm flex justify-between items-center cursor-pointer hover:opacity-80 ${
                                      isUsed ? 'bg-red-600' : 'bg-gray-600'
                                    }`}
                                    onClick={() => navigator.clipboard.writeText(variant)}
                                    title="Нажмите чтобы скопировать"
                                  >
                                    <span className="truncate">
                                      <span className="text-xs opacity-70">#{variantIndex}</span> {variant}
                                    </span>
                                    {isUsed && <span className="ml-2 text-xs">✓ Использован</span>}
                                  </div>
                                );
                              })}
                            </div>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                  
                  <Pagination 
                    pagination={emailsPagination} 
                    onPageChange={(page) => fetchEmails(page)} 
                  />
                </>
              )}
            </div>
          </div>
        )}

        {/* Templates Tab */}
        {activeTab === 'templates' && (
          <div className="space-y-6">
            <div className="bg-gray-800 p-6 rounded-lg">
              <div className="flex justify-between items-center mb-4">
                <h2 className="text-xl font-semibold text-blue-400">⚙️ Шаблоны аккаунтов</h2>
                <button
                  onClick={() => setTemplateBuilder(prev => ({ ...prev, showBuilder: !prev.showBuilder }))}
                  className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded"
                >
                  {templateBuilder.showBuilder ? 'Скрыть конструктор' : '➕ Создать шаблон'}
                </button>
              </div>

              {/* Template Builder */}
              {templateBuilder.showBuilder && (
                <div className="mb-6 p-4 bg-gray-700 rounded border border-blue-500">
                  <h3 className="font-semibold text-blue-300 mb-4">🛠️ Конструктор шаблона</h3>
                  
                  <div className="mb-4">
                    <label className="block text-sm font-medium text-gray-300 mb-2">
                      Название шаблона:
                    </label>
                    <input
                      type="text"
                      value={templateBuilder.name}
                      onChange={(e) => setTemplateBuilder(prev => ({ ...prev, name: e.target.value }))}
                      placeholder="Например: Соцсети, Форумы, Игры"
                      className="w-full px-4 py-2 bg-gray-600 border border-gray-500 rounded focus:border-blue-500 focus:outline-none"
                    />
                  </div>

                  <div className="mb-4">
                    <label className="block text-sm font-medium text-gray-300 mb-2">
                      Добавить поля:
                    </label>
                    <div className="flex flex-wrap gap-2 mb-4">
                      <button onClick={() => addFieldToTemplate('username')} className="px-3 py-1 bg-green-600 hover:bg-green-700 rounded text-sm" title="Генерирует случайное имя пользователя">👤 Username</button>
                      <button onClick={() => addFieldToTemplate('password')} className="px-3 py-1 bg-red-600 hover:bg-red-700 rounded text-sm" title="Генерирует пароль заданной длины">🔐 Password</button>
                      <button onClick={() => addFieldToTemplate('phone')} className="px-3 py-1 bg-purple-600 hover:bg-purple-700 rounded text-sm" title="Генерирует телефон по паттерну (x = цифра)">📱 Phone</button>
                      <button onClick={() => addFieldToTemplate('name')} className="px-3 py-1 bg-yellow-600 hover:bg-yellow-700 rounded text-sm" title="Генерирует случайное имя">👨 Name</button>
                      <button onClick={() => addFieldToTemplate('address')} className="px-3 py-1 bg-blue-600 hover:bg-blue-700 rounded text-sm" title="Генерирует полный адрес с улицей, городом, страной и индексом">🏠 Address</button>
                      <button onClick={() => addFieldToTemplate('country')} className="px-3 py-1 bg-indigo-600 hover:bg-indigo-700 rounded text-sm" title="Генерирует название страны">🌍 Country</button>
                      <button onClick={() => addFieldToTemplate('city')} className="px-3 py-1 bg-teal-600 hover:bg-teal-700 rounded text-sm" title="Генерирует название города">🏙️ City</button>
                      <button onClick={() => addFieldToTemplate('zip')} className="px-3 py-1 bg-orange-600 hover:bg-orange-700 rounded text-sm" title="Генерирует почтовый индекс">📮 ZIP</button>
                      <button onClick={() => addFieldToTemplate('static')} className="px-3 py-1 bg-gray-600 hover:bg-gray-500 rounded text-sm" title="Фиксированное значение">📝 Static</button>
                    </div>
                  </div>

                  {/* Fields List */}
                  {templateBuilder.fields.length > 0 && (
                    <div className="mb-4 space-y-3">
                      <h4 className="font-medium text-gray-300">Поля шаблона:</h4>
                      {templateBuilder.fields.map((field) => (
                        <div key={field.id} className="bg-gray-600 p-3 rounded flex items-center gap-3">
                          <div className="flex-1 grid grid-cols-1 md:grid-cols-3 gap-2">
                            <input
                              type="text"
                              value={field.field_name}
                              onChange={(e) => updateField(field.id, { field_name: e.target.value })}
                              placeholder="Название поля"
                              className="px-2 py-1 bg-gray-500 border border-gray-400 rounded text-sm"
                            />
                            
                            {field.field_type === 'static' && (
                              <input
                                type="text"
                                value={field.static_value}
                                onChange={(e) => updateField(field.id, { static_value: e.target.value })}
                                placeholder="Фиксированное значение"
                                className="px-2 py-1 bg-gray-500 border border-gray-400 rounded text-sm"
                              />
                            )}
                            
                            {field.field_type === 'password' && (
                              <input
                                type="number"
                                value={field.length}
                                onChange={(e) => updateField(field.id, { length: parseInt(e.target.value) || 8 })}
                                placeholder="Длина пароля"
                                min="4"
                                max="32"
                                className="px-2 py-1 bg-gray-500 border border-gray-400 rounded text-sm"
                              />
                            )}
                            
                            {field.field_type === 'phone' && (
                              <input
                                type="text"
                                value={field.pattern}
                                onChange={(e) => updateField(field.id, { pattern: e.target.value })}
                                placeholder="Паттерн (x = цифра)"
                                className="px-2 py-1 bg-gray-500 border border-gray-400 rounded text-sm"
                              />
                            )}
                            
                            {(field.field_type === 'country' || field.field_type === 'city' || field.field_type === 'zip') && (
                              <select
                                value={field.pattern || ''}
                                onChange={(e) => updateField(field.id, { pattern: e.target.value })}
                                className="px-2 py-1 bg-gray-500 border border-gray-400 rounded text-sm"
                              >
                                <option value="">Случайная страна</option>
                                <option value="US">🇺🇸 США</option>
                                <option value="GB">🇬🇧 Великобритания</option>
                                <option value="DE">🇩🇪 Германия</option>
                                <option value="FR">🇫🇷 Франция</option>
                                <option value="IT">🇮🇹 Италия</option>
                                <option value="ES">🇪🇸 Испания</option>
                                <option value="RU">🇷🇺 Россия</option>
                                <option value="CA">🇨🇦 Канада</option>
                                <option value="AU">🇦🇺 Австралия</option>
                                <option value="JP">🇯🇵 Япония</option>
                              </select>
                            )}
                            
                            <span className="px-2 py-1 bg-blue-600 rounded text-sm text-center">
                              {field.field_type}
                            </span>
                          </div>
                          
                          <button
                            onClick={() => removeField(field.id)}
                            className="px-2 py-1 bg-red-600 hover:bg-red-700 rounded text-sm"
                          >
                            ❌
                          </button>
                        </div>
                      ))}
                    </div>
                  )}

                  <div className="flex gap-3">
                    <button
                      onClick={saveTemplate}
                      className="px-6 py-2 bg-green-600 hover:bg-green-700 rounded"
                    >
                      💾 Сохранить шаблон
                    </button>
                    <button
                      onClick={() => setTemplateBuilder({ name: '', fields: [], showBuilder: false })}
                      className="px-6 py-2 bg-gray-600 hover:bg-gray-500 rounded"
                    >
                      Отмена
                    </button>
                  </div>
                </div>
              )}

              {/* Templates List */}
              <div>
                {templatesPagination.total > 0 && (
                  <p className="text-sm text-gray-400 mb-4">
                    Всего шаблонов: {templatesPagination.total}
                  </p>
                )}

                {templates.length === 0 ? (
                  <p className="text-gray-400">Нет созданных шаблонов</p>
                ) : (
                  <>
                    <div className="grid gap-4">
                      {templates.map((template) => (
                        <div key={template.id} className="border border-gray-700 rounded p-4">
                          <div className="flex justify-between items-start mb-2">
                            <h3 className="font-semibold text-green-300">{template.name}</h3>
                            <button
                              onClick={() => deleteTemplate(template.id)}
                              className="px-3 py-1 bg-red-600 hover:bg-red-700 rounded text-sm"
                            >
                              🗑️ Удалить
                            </button>
                          </div>
                          <div className="bg-gray-700 p-3 rounded">
                            <p className="text-sm text-gray-300 mb-2">Поля шаблона:</p>
                          <div className="space-y-1">
                            {Array.isArray(template.fields) ? template.fields.map((field, idx) => (
                              <div key={idx} className="text-sm text-gray-400 flex items-center gap-2">
                                <span className="w-2 h-2 bg-blue-500 rounded-full"></span>
                                <span className="text-blue-300 font-medium">{field.field_name || field.field_type}</span> 
                                <span className="text-gray-500">
                                  ({field.field_type}
                                  {field.field_type === 'static' && field.static_value && `: "${field.static_value}"`}
                                  {field.field_type === 'password' && field.length && `: ${field.length} символов`}
                                  {field.field_type === 'phone' && field.pattern && `: ${field.pattern}`}
                                  {(field.field_type === 'country' || field.field_type === 'city' || field.field_type === 'zip') && field.pattern && `: ${field.pattern}`})
                                </span>
                                {field.field_type === 'address' && <span className="text-xs bg-purple-600 px-1 py-0.5 rounded">🏠 полный адрес</span>}
                                {field.field_type === 'country' && <span className="text-xs bg-indigo-600 px-1 py-0.5 rounded">🌍 страна</span>}
                                {field.field_type === 'city' && <span className="text-xs bg-teal-600 px-1 py-0.5 rounded">🏙️ город</span>}
                                {field.field_type === 'zip' && <span className="text-xs bg-orange-600 px-1 py-0.5 rounded">📮 индекс</span>}
                              </div>
                            )) : (
                              <div className="text-sm text-gray-400">
                                • Старый формат шаблона
                              </div>
                            )}
                          </div>
                          </div>
                        </div>
                      ))}
                    </div>
                    
                    <Pagination 
                      pagination={templatesPagination} 
                      onPageChange={(page) => fetchTemplates(page)} 
                    />
                  </>
                )}
              </div>
            </div>
          </div>
        )}

        {/* Accounts Tab */}
        {activeTab === 'accounts' && (
          <div className="space-y-6">
            <div className="bg-gray-800 p-6 rounded-lg">
              <div className="flex justify-between items-center mb-4">
                <h2 className="text-xl font-semibold text-blue-400">👤 Сгенерированные аккаунты</h2>
                <div className="space-x-2">
                  <button
                    onClick={() => exportData('csv')}
                    className="px-4 py-2 bg-green-600 hover:bg-green-700 rounded"
                  >
                    📤 Export CSV
                  </button>
                  <button
                    onClick={() => exportData('json')}
                    className="px-4 py-2 bg-purple-600 hover:bg-purple-700 rounded"
                  >
                    📤 Export JSON
                  </button>
                  <button
                    onClick={clearAllAccounts}
                    className="px-4 py-2 bg-red-600 hover:bg-red-700 rounded font-semibold"
                    title="Удалить все сгенерированные аккаунты"
                  >
                    🗑️ Очистить всё
                  </button>
                </div>
              </div>

              {/* Generate Account Section */}
              {templates.length > 0 && availableEmails.length > 0 && (
                <div className="mb-6 p-4 bg-gray-700 rounded">
                  <h3 className="font-semibold text-green-300 mb-3">🧪 Сгенерировать новый аккаунт</h3>
                  <div className="grid md:grid-cols-2 gap-4">
                    <select className="px-4 py-2 bg-gray-600 border border-gray-500 rounded focus:border-blue-500 focus:outline-none">
                      <option value="">Выберите шаблон</option>
                      {templates.map(template => (
                        <option key={template.id} value={template.id}>{template.name}</option>
                      ))}
                    </select>
                    <div className="space-y-2">
                      <select className="w-full px-4 py-2 bg-gray-600 border border-gray-500 rounded focus:border-blue-500 focus:outline-none">
                        <option value="">Выберите email вариант</option>
                        {availableEmails.map((emailItem) => (
                          <option key={emailItem.global_index} value={emailItem.email}>
                            №{emailItem.email_number}.{emailItem.global_index} - {emailItem.email}
                          </option>
                        ))}
                      </select>
                      {/* Available emails pagination */}
                      {availableEmailsPagination.total_pages > 1 && (
                        <div className="flex justify-between items-center text-sm text-gray-400">
                          <span>Доступно email: {availableEmailsPagination.total}</span>
                          <div className="flex gap-2">
                            <button
                              onClick={() => fetchAvailableEmails(Math.max(1, availableEmailsPagination.page - 1))}
                              disabled={availableEmailsPagination.page === 1}
                              className="px-2 py-1 bg-gray-600 rounded disabled:opacity-50"
                            >
                              ←
                            </button>
                            <span>{availableEmailsPagination.page} / {availableEmailsPagination.total_pages}</span>
                            <button
                              onClick={() => fetchAvailableEmails(Math.min(availableEmailsPagination.total_pages, availableEmailsPagination.page + 1))}
                              disabled={availableEmailsPagination.page === availableEmailsPagination.total_pages}
                              className="px-2 py-1 bg-gray-600 rounded disabled:opacity-50"
                            >
                              →
                            </button>
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                  <button
                    onClick={() => {
                      const templateSelect = document.querySelector('select');
                      const emailSelect = document.querySelectorAll('select')[1];
                      if (templateSelect.value && emailSelect.value) {
                        generateAccount(templateSelect.value, emailSelect.value);
                      } else {
                        alert('Выберите шаблон и email');
                      }
                    }}
                    className="mt-3 px-6 py-2 bg-blue-600 hover:bg-blue-700 rounded"
                  >
                    🧪 Генерировать
                  </button>
                </div>
              )}

              {/* Show message if no available emails */}
              {templates.length > 0 && availableEmails.length === 0 && emails.length > 0 && (
                <div className="mb-6 p-4 bg-orange-900 rounded border border-orange-600">
                  <h3 className="font-semibold text-orange-300 mb-2">⚠️ Нет доступных email адресов</h3>
                  <p className="text-orange-200 text-sm">
                    Все email варианты уже использованы для генерации аккаунтов. 
                    Удалите неиспользованные аккаунты или добавьте новые email адреса.
                  </p>
                </div>
              )}

              {/* Accounts List */}
              {accountsPagination.total > 0 && (
                <p className="text-sm text-gray-400 mb-4">
                  Всего аккаунтов: {accountsPagination.total}
                </p>
              )}

              {accounts.length === 0 ? (
                <p className="text-gray-400">Нет сгенерированных аккаунтов</p>
              ) : (
                <>
                  <div className="grid gap-4">
                    {accounts.map((account, index) => {
                      const globalIndex = (accountsPagination.page - 1) * 30 + index + 1;
                      return (
                        <div key={account.id} className="border border-gray-700 rounded-lg p-4 hover:border-gray-600 transition-all">
                          <div className="flex justify-between items-start mb-3">
                            <div className="flex items-center gap-2">
                              <span className="bg-blue-600 text-white px-2 py-1 rounded text-sm">#{globalIndex}</span>
                              <h3 className="font-semibold text-green-300">{account.template_used}</h3>
                              <span className={`px-2 py-1 rounded text-xs ${
                                account.used ? 'bg-red-600' : 'bg-green-600'
                              }`}>
                                {account.used ? '❌ Использован' : '✅ Доступен'}
                              </span>
                            </div>
                            <div className="flex gap-2">
                              <button
                                onClick={() => toggleAccountUsed(account.id)}
                                className={`px-3 py-1 rounded text-sm ${
                                  account.used 
                                    ? 'bg-green-600 hover:bg-green-700' 
                                    : 'bg-yellow-600 hover:bg-yellow-700'
                                }`}
                              >
                                {account.used ? '✅ Отметить доступным' : '❌ Отметить использованным'}
                              </button>
                              <div className="relative">
                                <button
                                  onClick={() => getVerificationCodes(account.email, `get-code-${account.id}`)}
                                  className={`px-3 py-1 rounded text-sm ${
                                    codeSearchStates[`get-code-${account.id}`] 
                                      ? 'bg-gray-600 cursor-not-allowed' 
                                      : 'bg-blue-600 hover:bg-blue-700'
                                  }`}
                                  disabled={codeSearchStates[`get-code-${account.id}`]}
                                >
                                  {codeSearchStates[`get-code-${account.id}`] ? '🔄 Поиск...' : '📥 Получить код'}
                                </button>
                                <ProgressBar 
                                  progress={codeSearchStates[`get-code-${account.id}_progress`] || 0} 
                                  isActive={codeSearchStates[`get-code-${account.id}`]} 
                                />
                              </div>
                              <button
                                onClick={() => saveAccount(account.id)}
                                className={`px-3 py-1 rounded text-sm ${
                                  saveAccountStates[account.id] === 'saved' 
                                    ? 'bg-green-600 hover:bg-green-700' 
                                    : saveAccountStates[account.id] === 'saving'
                                    ? 'bg-gray-600 cursor-not-allowed'
                                    : 'bg-purple-600 hover:bg-purple-700'
                                }`}
                                disabled={saveAccountStates[account.id] === 'saving'}
                              >
                                {saveAccountStates[account.id] === 'saved' 
                                  ? '💾 Сохранено!✅' 
                                  : saveAccountStates[account.id] === 'saving' 
                                  ? '💾 Сохраняется...' 
                                  : '💾 Сохранить'
                                }
                              </button>
                              <button
                                onClick={() => deleteAccount(account.id)}
                                className={`px-3 py-1 rounded text-sm ${
                                  deleteStates[account.id] === 'deleted' 
                                    ? 'bg-green-600 hover:bg-green-700' 
                                    : deleteStates[account.id] === 'deleting'
                                    ? 'bg-gray-600 cursor-not-allowed'
                                    : 'bg-red-600 hover:bg-red-700'
                                }`}
                                disabled={deleteStates[account.id] === 'deleting'}
                              >
                                {deleteStates[account.id] === 'deleted' 
                                  ? 'Удалено✅' 
                                  : deleteStates[account.id] === 'deleting' 
                                  ? 'Удаляется...' 
                                  : '🗑️ Удалить'
                                }
                              </button>
                            </div>
                          </div>
                          
                          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4 mb-3">
                            <div className="bg-gray-700 p-3 rounded">
                              <div className="flex justify-between items-center mb-1">
                                <span className="text-xs text-gray-400">📧 Email {account.email_number ? `(№${account.email_number})` : ''}</span>
                                <CopyButton 
                                  text={account.email} 
                                  buttonId={`email-${account.id}`}
                                />
                              </div>
                              <p className="text-sm font-mono text-green-300 truncate">{account.email}</p>
                            </div>
                            
                            <div className="bg-gray-700 p-3 rounded">
                              <div className="flex justify-between items-center mb-1">
                                <span className="text-xs text-gray-400">👤 Username</span>
                                <CopyButton 
                                  text={account.username} 
                                  buttonId={`username-${account.id}`}
                                />
                              </div>
                              <p className="text-sm font-mono text-blue-300">{account.username}</p>
                            </div>
                            
                            <div className="bg-gray-700 p-3 rounded">
                              <div className="flex justify-between items-center mb-1">
                                <span className="text-xs text-gray-400">🔐 Password</span>
                                <CopyButton 
                                  text={account.password} 
                                  buttonId={`password-${account.id}`}
                                />
                              </div>
                              <p className="text-sm font-mono text-yellow-300">{account.password}</p>
                            </div>
                            
                            {account.phone && (
                              <div className="bg-gray-700 p-3 rounded">
                                <div className="flex justify-between items-center mb-1">
                                  <span className="text-xs text-gray-400">📱 Phone</span>
                                  <CopyButton 
                                    text={account.phone} 
                                    buttonId={`phone-${account.id}`}
                                  />
                                </div>
                                <p className="text-sm font-mono text-purple-300">{account.phone}</p>
                              </div>
                            )}
                            
                            {(account.first_name || account.last_name) && (
                              <div className="bg-gray-700 p-3 rounded">
                                <div className="flex justify-between items-center mb-1">
                                  <span className="text-xs text-gray-400">👨 Name</span>
                                  <CopyButton 
                                    text={`${account.first_name || ''} ${account.last_name || ''}`.trim()} 
                                    buttonId={`name-${account.id}`}
                                  />
                                </div>
                                <p className="text-sm text-orange-300">
                                  {account.first_name && account.last_name 
                                    ? `${account.first_name} ${account.last_name}` 
                                    : account.first_name || account.last_name}
                                </p>
                              </div>
                            )}
                            
                            {account.birth_date && (
                              <div className="bg-gray-700 p-3 rounded">
                                <div className="flex justify-between items-center mb-1">
                                  <span className="text-xs text-gray-400">📅 Birth Date</span>
                                  <CopyButton 
                                    text={account.birth_date} 
                                    buttonId={`birthdate-${account.id}`}
                                  />
                                </div>
                                <p className="text-sm text-pink-300">{account.birth_date}</p>
                              </div>
                            )}
                            
                            {/* Display additional fields from template */}
                            {account.additional_data && Object.entries(account.additional_data).map(([key, value]) => {
                              if (['email', 'username', 'password', 'phone', 'first_name', 'last_name', 'birth_date'].includes(key)) {
                                return null; // Skip already displayed fields
                              }
                              return (
                                <div key={key} className="bg-gray-700 p-3 rounded">
                                  <div className="flex justify-between items-center mb-1">
                                    <span className="text-xs text-gray-400 capitalize">🔹 {key.replace('_', ' ')}</span>
                                    <CopyButton 
                                      text={value} 
                                      buttonId={`${key}-${account.id}`}
                                    />
                                  </div>
                                  <p className="text-sm text-cyan-300">{value}</p>
                                </div>
                              );
                            })}
                            
                            {/* Display email results if available */}
                            {emailResults[account.email] && (
                              <div className="bg-gradient-to-r from-blue-900 to-indigo-900 p-3 rounded border border-blue-600 col-span-full">
                                <div className="flex justify-between items-center mb-3">
                                  <span className="text-xs text-blue-300 font-semibold">📬 Последнее письмо ({emailResults[account.email].timestamp})</span>
                                </div>
                                
                                {/* Horizontal layout: left - codes/links, right - content */}
                                <div className="flex gap-6">
                                  {/* Left side - Codes and Links */}
                                  <div className="flex-shrink-0 min-w-0 w-2/5">
                                    {emailResults[account.email].codes.length > 0 && (
                                      <div className="mb-3">
                                        <span className="text-xs text-green-300">🔑 Коды:</span>
                                        <div className="flex flex-wrap gap-1 mt-1">
                                          {emailResults[account.email].codes.map((code, idx) => (
                                            <CopyButton
                                              key={idx}
                                              text={code}
                                              buttonId={`code-${account.id}-${idx}`}
                                              className="px-2 py-1 bg-green-700 hover:bg-green-600 rounded text-xs"
                                            >
                                              {code}
                                            </CopyButton>
                                          ))}
                                        </div>
                                      </div>
                                    )}
                                    
                                    {emailResults[account.email].links.length > 0 && (
                                      <div>
                                        <span className="text-xs text-blue-300">🔗 Ссылки:</span>
                                        <div className="space-y-1 mt-1">
                                          {emailResults[account.email].links.map((link, idx) => (
                                            <div key={idx}>
                                              <CopyButton
                                                text={link}
                                                buttonId={`link-${account.id}-${idx}`}
                                                className="w-full text-left px-2 py-1 bg-blue-700 hover:bg-blue-600 rounded text-xs break-words"
                                                children={`📋 ${link.length > 45 ? link.substring(0, 42) + '...' : link}`}
                                              />
                                            </div>
                                          ))}
                                        </div>
                                      </div>
                                    )}
                                  </div>
                                  
                                  {/* Right side - Email Content */}
                                  {emailResults[account.email].content && (
                                    <div className="flex-1 min-w-0">
                                      <span className="text-xs text-gray-300">📧 Содержимое:</span>
                                      <div className="bg-gray-800 p-3 rounded text-sm text-gray-300 mt-1 h-32 overflow-y-auto whitespace-pre-wrap border border-gray-600">
                                        {emailResults[account.email].content}
                                      </div>
                                    </div>
                                  )}
                                </div>
                              </div>
                            )}
                          </div>
                          
                          <div className="text-xs text-gray-400 flex justify-between items-center">
                            <span>Создан: {new Date(account.created_at).toLocaleString()}</span>
                            <CopyButton
                              text={`Email: ${account.email}\nUsername: ${account.username}\nPassword: ${account.password}${account.phone ? `\nPhone: ${account.phone}` : ''}${account.first_name || account.last_name ? `\nName: ${account.first_name || ''} ${account.last_name || ''}`.trim() : ''}`}
                              buttonId={`copy-all-${account.id}`}
                              className="px-2 py-1 bg-gray-600 hover:bg-gray-500 rounded text-xs"
                            >
                              📋 Копировать все данные
                            </CopyButton>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                  
                  <Pagination 
                    pagination={accountsPagination} 
                    onPageChange={(page) => fetchAccounts(page)} 
                  />
                </>
              )}
            </div>
          </div>
        )}

        {/* Saved Accounts Tab */}
        {activeTab === 'saved' && (
          <div className="space-y-6">
            <div className="bg-gray-800 p-6 rounded-lg">
              <h2 className="text-xl font-semibold mb-4 text-purple-400">💾 Сохраненные аккаунты</h2>
              
              {savedAccountsPagination.total > 0 && (
                <p className="text-sm text-gray-400 mb-4">
                  Всего сохраненных аккаунтов: {savedAccountsPagination.total}
                </p>
              )}

              {savedAccounts.length === 0 ? (
                <p className="text-gray-400">Нет сохраненных аккаунтов</p>
              ) : (
                <>
                  <div className="grid gap-4">
                    {savedAccounts.map((account, index) => {
                      const globalIndex = (savedAccountsPagination.page - 1) * 100 + index + 1;
                      return (
                        <div key={account.id} className="border border-purple-700 rounded-lg p-4 hover:border-purple-600 transition-all">
                          <div className="flex justify-between items-start mb-3">
                            <div className="flex items-center gap-2">
                              <span className="bg-purple-600 text-white px-2 py-1 rounded text-sm">#{globalIndex}</span>
                              <h3 className="font-semibold text-purple-300">{account.template_used}</h3>
                              <span className="px-2 py-1 rounded text-xs bg-purple-600">
                                💾 Сохранен
                              </span>
                            </div>
                            <div className="flex gap-2">
                              <div className="relative">
                                <button
                                  onClick={() => getVerificationCodes(account.email, `get-code-saved-${account.id}`)}
                                  className={`px-3 py-1 rounded text-sm ${
                                    codeSearchStates[`get-code-saved-${account.id}`] 
                                      ? 'bg-gray-600 cursor-not-allowed' 
                                      : 'bg-blue-600 hover:bg-blue-700'
                                  }`}
                                  disabled={codeSearchStates[`get-code-saved-${account.id}`]}
                                >
                                  {codeSearchStates[`get-code-saved-${account.id}`] ? '🔄 Поиск...' : '📥 Получить код'}
                                </button>
                                <ProgressBar 
                                  progress={codeSearchStates[`get-code-saved-${account.id}_progress`] || 0} 
                                  isActive={codeSearchStates[`get-code-saved-${account.id}`]} 
                                />
                              </div>
                              <button
                                onClick={() => deleteSavedAccount(account.id)}
                                className={`px-3 py-1 rounded text-sm ${
                                  deleteSavedStates[account.id] === 'deleted' 
                                    ? 'bg-green-600 hover:bg-green-700' 
                                    : deleteSavedStates[account.id] === 'deleting'
                                    ? 'bg-gray-600 cursor-not-allowed'
                                    : 'bg-red-600 hover:bg-red-700'
                                }`}
                                disabled={deleteSavedStates[account.id] === 'deleting'}
                              >
                                {deleteSavedStates[account.id] === 'deleted' 
                                  ? 'Удалено✅' 
                                  : deleteSavedStates[account.id] === 'deleting' 
                                  ? 'Удаляется...' 
                                  : '🗑️ Удалить'
                                }
                              </button>
                            </div>
                          </div>
                          
                          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4 mb-3">
                            <div className="bg-gray-700 p-3 rounded">
                              <div className="flex justify-between items-center mb-1">
                                <span className="text-xs text-gray-400">📧 Email {account.email_number ? `(№${account.email_number})` : ''}</span>
                                <CopyButton
                                  text={account.email}
                                  buttonId={`copy-email-${account.id}`}
                                  className="text-xs text-blue-400 hover:text-blue-300"
                                />
                              </div>
                              <p className="text-sm font-mono text-green-300 truncate">{account.email}</p>
                            </div>
                            
                            <div className="bg-gray-700 p-3 rounded">
                              <div className="flex justify-between items-center mb-1">
                                <span className="text-xs text-gray-400">👤 Username</span>
                                <CopyButton 
                                  text={account.username} 
                                  buttonId={`username-${account.id}`}
                                />
                              </div>
                              <p className="text-sm font-mono text-blue-300">{account.username}</p>
                            </div>
                            
                            <div className="bg-gray-700 p-3 rounded">
                              <div className="flex justify-between items-center mb-1">
                                <span className="text-xs text-gray-400">🔐 Password</span>
                                <CopyButton 
                                  text={account.password} 
                                  buttonId={`password-${account.id}`}
                                />
                              </div>
                              <p className="text-sm font-mono text-yellow-300">{account.password}</p>
                            </div>
                            
                            {account.phone && (
                              <div className="bg-gray-700 p-3 rounded">
                                <div className="flex justify-between items-center mb-1">
                                  <span className="text-xs text-gray-400">📱 Phone</span>
                                  <CopyButton 
                                    text={account.phone} 
                                    buttonId={`phone-${account.id}`}
                                  />
                                </div>
                                <p className="text-sm font-mono text-purple-300">{account.phone}</p>
                              </div>
                            )}
                            
                            {(account.first_name || account.last_name) && (
                              <div className="bg-gray-700 p-3 rounded">
                                <div className="flex justify-between items-center mb-1">
                                  <span className="text-xs text-gray-400">👨 Name</span>
                                  <CopyButton 
                                    text={`${account.first_name || ''} ${account.last_name || ''}`.trim()} 
                                    buttonId={`name-${account.id}`}
                                  />
                                </div>
                                <p className="text-sm font-mono text-orange-300">
                                  {`${account.first_name || ''} ${account.last_name || ''}`.trim()}
                                </p>
                              </div>
                            )}
                            
                            {account.birth_date && (
                              <div className="bg-gray-700 p-3 rounded">
                                <div className="flex justify-between items-center mb-1">
                                  <span className="text-xs text-gray-400">📅 Birth Date</span>
                                  <CopyButton 
                                    text={account.birth_date} 
                                    buttonId={`birthdate-${account.id}`}
                                  />
                                </div>
                                <p className="text-sm font-mono text-pink-300">{account.birth_date}</p>
                              </div>
                            )}
                            
                            {account.additional_data && Object.entries(account.additional_data).map(([key, value]) => (
                              <div key={key} className="bg-gray-700 p-3 rounded">
                                <div className="flex justify-between items-center mb-1">
                                  <span className="text-xs text-gray-400 capitalize">🔹 {key.replace('_', ' ')}</span>
                                  <CopyButton
                                    text={value}
                                    buttonId={`copy-${key}-${account.id}`}
                                    className="text-xs text-blue-400 hover:text-blue-300"
                                  />
                                </div>
                                <p className="text-sm font-mono text-cyan-300">{value}</p>
                              </div>
                            ))}
                          </div>
                          
                          {/* Display saved email results if available */}
                          {account.email_results && (
                            <div className="bg-gradient-to-r from-blue-900 to-indigo-900 p-3 rounded border border-blue-600 col-span-full mt-3">
                              <div className="flex justify-between items-center mb-3">
                                <span className="text-xs text-blue-300 font-semibold">📬 Сохраненное письмо ({account.email_results.timestamp})</span>
                              </div>
                              
                              {/* Horizontal layout: left - codes/links, right - content */}
                              <div className="flex gap-6">
                                {/* Left side - Codes and Links */}
                                <div className="flex-shrink-0 min-w-0 w-2/5">
                                  {account.email_results.codes && account.email_results.codes.length > 0 && (
                                    <div className="mb-3">
                                      <span className="text-xs text-green-300">🔑 Коды:</span>
                                      <div className="flex flex-wrap gap-1 mt-1">
                                        {account.email_results.codes.map((code, idx) => (
                                          <CopyButton
                                            key={idx}
                                            text={code}
                                            buttonId={`saved-code-${account.id}-${idx}`}
                                            className="px-2 py-1 bg-green-700 hover:bg-green-600 rounded text-xs"
                                          >
                                            {code}
                                          </CopyButton>
                                        ))}
                                      </div>
                                    </div>
                                  )}
                                  
                                  {account.email_results.links && account.email_results.links.length > 0 && (
                                    <div>
                                      <span className="text-xs text-blue-300">🔗 Ссылки:</span>
                                      <div className="space-y-1 mt-1">
                                        {account.email_results.links.map((link, idx) => (
                                          <div key={idx}>
                                            <CopyButton
                                              text={link}
                                              buttonId={`saved-link-${account.id}-${idx}`}
                                              className="w-full text-left px-2 py-1 bg-blue-700 hover:bg-blue-600 rounded text-xs break-words"
                                              children={`📋 ${link.length > 45 ? link.substring(0, 42) + '...' : link}`}
                                            />
                                          </div>
                                        ))}
                                      </div>
                                    </div>
                                  )}
                                </div>
                                
                                {/* Right side - Email Content */}
                                {account.email_results.content && (
                                  <div className="flex-1 min-w-0">
                                    <span className="text-xs text-gray-300">📧 Содержимое:</span>
                                    <div className="bg-gray-800 p-3 rounded text-sm text-gray-300 mt-1 h-32 overflow-y-auto whitespace-pre-wrap border border-gray-600">
                                      {account.email_results.content}
                                    </div>
                                  </div>
                                )}
                              </div>
                            </div>
                          )}
                          
                          <div className="text-xs text-gray-400 flex justify-between items-center mt-3">
                            <span>Сохранен: {new Date(account.saved_at).toLocaleString()}</span>
                            <CopyButton
                              text={`Email: ${account.email}\nUsername: ${account.username}\nPassword: ${account.password}${account.phone ? `\nPhone: ${account.phone}` : ''}${account.first_name || account.last_name ? `\nName: ${account.first_name || ''} ${account.last_name || ''}`.trim() : ''}`}
                              buttonId={`copy-all-${account.id}`}
                              className="px-2 py-1 bg-gray-600 hover:bg-gray-500 rounded text-xs"
                            >
                              📋 Копировать все данные
                            </CopyButton>
                          </div>
                          
                          {account.notes && (
                            <div className="mt-3 p-2 bg-purple-900 rounded">
                              <span className="text-xs text-purple-400">📝 Заметки:</span>
                              <p className="text-sm text-purple-300">{account.notes}</p>
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                  
                  <Pagination 
                    pagination={savedAccountsPagination} 
                    onPageChange={(page) => fetchSavedAccounts(page)} 
                  />
                </>
              )}
            </div>
          </div>
        )}

        {/* Settings Tab */}
        {activeTab === 'settings' && (
          <div className="space-y-6">
            <div className="bg-gray-800 p-6 rounded-lg">
              <h2 className="text-xl font-semibold mb-4 text-blue-400">🔧 Настройки почты</h2>
              <p className="text-gray-300 mb-4">
                Добавьте настройки для получения кодов подтверждения из писем
              </p>
              
              <form onSubmit={handleAddEmailSettings} className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-2">
                    Email адрес
                  </label>
                  <input
                    type="email"
                    value={emailSettings.email}
                    onChange={(e) => setEmailSettings({...emailSettings, email: e.target.value})}
                    className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded focus:border-blue-500 focus:outline-none"
                    required
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-2">
                    Провайдер
                  </label>
                  <select
                    value={emailSettings.provider}
                    onChange={(e) => setEmailSettings({...emailSettings, provider: e.target.value})}
                    className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded focus:border-blue-500 focus:outline-none"
                  >
                    <option value="outlook">Outlook/Hotmail</option>
                    <option value="gmail">Gmail</option>
                  </select>
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-300 mb-2">
                    Пароль приложения
                  </label>
                  <input
                    type="password"
                    value={emailSettings.appPassword}
                    onChange={(e) => setEmailSettings({...emailSettings, appPassword: e.target.value})}
                    className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded focus:border-blue-500 focus:outline-none"
                    required
                  />
                  <p className="text-xs text-gray-400 mt-1">
                    Для Outlook: создайте пароль приложения в настройках безопасности
                  </p>
                </div>
                
                <button 
                  type="submit"
                  className="px-6 py-2 bg-blue-600 hover:bg-blue-700 rounded transition-colors"
                >
                  Сохранить настройки
                </button>
              </form>

              <div className="mt-8 p-4 bg-gray-700 rounded">
                <h3 className="font-semibold text-yellow-400 mb-2">💡 Инструкции</h3>
                <div className="text-sm text-gray-300 space-y-2">
                  <p><strong>Для Outlook/Hotmail:</strong></p>
                  <ol className="list-decimal list-inside ml-4 space-y-1">
                    <li>Перейдите в настройки безопасности аккаунта Microsoft</li>
                    <li>Включите двухфакторную аутентификацию</li>
                    <li>Создайте пароль приложения</li>
                    <li>Используйте этот пароль в поле выше</li>
                  </ol>
                  
                  <p className="mt-4"><strong>Для Gmail:</strong></p>
                  <ol className="list-decimal list-inside ml-4 space-y-1">
                    <li>Включите двухфакторную аутентификацию</li>
                    <li>Перейдите в "Пароли приложений"</li>
                    <li>Создайте пароль для "Почта"</li>
                    <li>Используйте сгенерированный пароль</li>
                  </ol>
                </div>
              </div>

              {/* Display connected email settings */}
              {connectedEmailSettings.length > 0 && (
                <div className="mt-6 p-4 bg-gray-700 rounded">
                  <h3 className="font-semibold text-green-400 mb-3">✅ Подключенные настройки почты</h3>
                  <div className="space-y-2">
                    {connectedEmailSettings.map((setting, index) => (
                      <div key={index} className="flex justify-between items-center bg-gray-600 p-3 rounded">
                        <div>
                          <span className="text-green-300 font-mono">{setting.email}</span>
                          <span className="ml-3 px-2 py-1 bg-blue-600 rounded text-xs uppercase">
                            {setting.provider}
                          </span>
                        </div>
                        <div className="text-sm text-gray-400">
                          Подключено: {setting.created_at ? new Date(setting.created_at).toLocaleString() : 'Недавно'}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default App;