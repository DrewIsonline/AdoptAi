import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import './App.css';

// Components
import { Button } from './components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './components/ui/card';
import { Input } from './components/ui/input';
import { Label } from './components/ui/label';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './components/ui/tabs';
import { Badge } from './components/ui/badge';
import { Avatar, AvatarFallback, AvatarImage } from './components/ui/avatar';
import { Progress } from './components/ui/progress';
import { Textarea } from './components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './components/ui/select';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from './components/ui/dialog';
import { Alert, AlertDescription } from './components/ui/alert';

// Icons
import { 
  Bot, Users, Zap, Shield, Star, Plus, Settings, LogOut, 
  User, CreditCard, BarChart3, MessageSquare, Code, Palette,
  BookOpen, Briefcase, CheckCircle, Smile, Headphones,
  Play, Edit, Trash2, Copy, Eye, EyeOff, Search, Filter,
  ChevronRight, TrendingUp, Award, Globe, Lock, Unlock,
  Download, Upload, Heart, Share2, Bell, Menu, X
} from 'lucide-react';

// API Configuration
const API_BASE_URL = process.env.NODE_ENV === 'production' 
  ? '/api' 
  : 'http://localhost:5000/api';

// API Service
class APIService {
  constructor() {
    this.token = localStorage.getItem('access_token');
  }

  setToken(token) {
    this.token = token;
    if (token) {
      localStorage.setItem('access_token', token);
    } else {
      localStorage.removeItem('access_token');
    }
  }

  async request(endpoint, options = {}) {
    const url = `${API_BASE_URL}${endpoint}`;
    const config = {
      headers: {
        'Content-Type': 'application/json',
        ...(this.token && { Authorization: `Bearer ${this.token}` }),
        ...options.headers,
      },
      ...options,
    };

    try {
      const response = await fetch(url, config);
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || 'Request failed');
      }

      return data;
    } catch (error) {
      console.error('API Request failed:', error);
      throw error;
    }
  }

  // Authentication
  async login(username, password) {
    const data = await this.request('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
    this.setToken(data.access_token);
    return data;
  }

  async register(userData) {
    const data = await this.request('/auth/register', {
      method: 'POST',
      body: JSON.stringify(userData),
    });
    this.setToken(data.access_token);
    return data;
  }

  async logout() {
    await this.request('/auth/logout', { method: 'POST' });
    this.setToken(null);
  }

  async getCurrentUser() {
    return this.request('/auth/me');
  }

  // Bots
  async getBots(params = {}) {
    const query = new URLSearchParams(params).toString();
    return this.request(`/bots?${query}`);
  }

  async getBot(botId) {
    return this.request(`/bots/${botId}`);
  }

  async createBot(botData) {
    return this.request('/bots', {
      method: 'POST',
      body: JSON.stringify(botData),
    });
  }

  async updateBot(botId, botData) {
    return this.request(`/bots/${botId}`, {
      method: 'PUT',
      body: JSON.stringify(botData),
    });
  }

  async deleteBot(botId) {
    return this.request(`/bots/${botId}`, { method: 'DELETE' });
  }

  async testBot(botId, input) {
    return this.request('/ai/test-bot', {
      method: 'POST',
      body: JSON.stringify({ bot_id: botId, input }),
    });
  }

  async getBotTemplates() {
    return this.request('/bots/templates');
  }

  async createBotFromTemplate(templateId, name) {
    return this.request('/bots/create-from-template', {
      method: 'POST',
      body: JSON.stringify({ template_id: templateId, name }),
    });
  }

  // AI Integration
  async getAIProviders() {
    return this.request('/ai/providers');
  }

  async chatWithAI(provider, model, messages, options = {}) {
    return this.request('/ai/chat', {
      method: 'POST',
      body: JSON.stringify({
        provider,
        model,
        messages,
        ...options,
      }),
    });
  }

  // Subscriptions
  async getSubscriptionPlans() {
    return this.request('/subscriptions/plans');
  }

  async getCurrentSubscription() {
    return this.request('/subscriptions/current');
  }

  async upgradeSubscription(tier, billingCycle) {
    return this.request('/subscriptions/upgrade', {
      method: 'POST',
      body: JSON.stringify({ tier, billing_cycle: billingCycle }),
    });
  }

  async getUsageStats() {
    return this.request('/subscriptions/usage');
  }

  // Marketplace
  async getMarketplaceBots(params = {}) {
    const query = new URLSearchParams(params).toString();
    return this.request(`/marketplace/bots?${query}`);
  }

  async downloadBot(listingId) {
    return this.request(`/marketplace/download/${listingId}`, {
      method: 'POST',
    });
  }
}

const api = new APIService();

// Authentication Context
const AuthContext = React.createContext();

function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('access_token');
    if (token) {
      api.setToken(token);
      api.getCurrentUser()
        .then(data => setUser(data.user))
        .catch(() => {
          localStorage.removeItem('access_token');
          api.setToken(null);
        })
        .finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, []);

  const login = async (username, password) => {
    const data = await api.login(username, password);
    setUser(data.user);
    return data;
  };

  const register = async (userData) => {
    const data = await api.register(userData);
    setUser(data.user);
    return data;
  };

  const logout = async () => {
    await api.logout();
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, login, register, logout, loading }}>
      {children}
    </AuthContext.Provider>
  );
}

function useAuth() {
  const context = React.useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}

// Login Component
function LoginPage() {
  const [isLogin, setIsLogin] = useState(true);
  const [formData, setFormData] = useState({
    username: '',
    email: '',
    password: '',
    first_name: '',
    last_name: ''
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const { login, register } = useAuth();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      if (isLogin) {
        await login(formData.username, formData.password);
      } else {
        await register(formData);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center p-4">
      <Card className="w-full max-w-md">
        <CardHeader className="text-center">
          <div className="flex items-center justify-center mb-4">
            <Bot className="h-8 w-8 text-blue-600 mr-2" />
            <span className="text-2xl font-bold text-gray-900">AdoptAI</span>
          </div>
          <CardTitle>{isLogin ? 'Welcome Back' : 'Create Account'}</CardTitle>
          <CardDescription>
            {isLogin ? 'Sign in to your account' : 'Join the AI community'}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            {error && (
              <Alert className="border-red-200 bg-red-50">
                <AlertDescription className="text-red-800">{error}</AlertDescription>
              </Alert>
            )}

            <div className="space-y-2">
              <Label htmlFor="username">Username</Label>
              <Input
                id="username"
                type="text"
                value={formData.username}
                onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                required
              />
            </div>

            {!isLogin && (
              <>
                <div className="space-y-2">
                  <Label htmlFor="email">Email</Label>
                  <Input
                    id="email"
                    type="email"
                    value={formData.email}
                    onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                    required
                  />
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div className="space-y-2">
                    <Label htmlFor="first_name">First Name</Label>
                    <Input
                      id="first_name"
                      type="text"
                      value={formData.first_name}
                      onChange={(e) => setFormData({ ...formData, first_name: e.target.value })}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="last_name">Last Name</Label>
                    <Input
                      id="last_name"
                      type="text"
                      value={formData.last_name}
                      onChange={(e) => setFormData({ ...formData, last_name: e.target.value })}
                    />
                  </div>
                </div>
              </>
            )}

            <div className="space-y-2">
              <Label htmlFor="password">Password</Label>
              <Input
                id="password"
                type="password"
                value={formData.password}
                onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                required
              />
            </div>

            <Button type="submit" className="w-full" disabled={loading}>
              {loading ? 'Please wait...' : (isLogin ? 'Sign In' : 'Create Account')}
            </Button>
          </form>

          <div className="mt-4 text-center">
            <Button
              variant="link"
              onClick={() => setIsLogin(!isLogin)}
              className="text-sm"
            >
              {isLogin ? "Don't have an account? Sign up" : 'Already have an account? Sign in'}
            </Button>
          </div>

          {isLogin && (
            <div className="mt-4 p-3 bg-blue-50 rounded-lg">
              <p className="text-sm text-blue-800 font-medium">Demo Account:</p>
              <p className="text-xs text-blue-600">Username: demo</p>
              <p className="text-xs text-blue-600">Password: Demo123!</p>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

// Dashboard Component
function Dashboard() {
  const { user } = useAuth();
  const [stats, setStats] = useState({
    bots: 0,
    workflows: 0,
    api_calls: 0,
    storage_used: 0
  });
  const [recentBots, setRecentBots] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const loadDashboardData = async () => {
      try {
        // Demo data for now since backend isn't connected
        setStats({
          bots: 3,
          workflows: 7,
          api_calls: 1247,
          storage_used: 45
        });
        setRecentBots([
          { id: '1', name: 'Customer Support Bot', category: 'customer_service', is_active: true },
          { id: '2', name: 'Creative Writer', category: 'creative', is_active: true },
          { id: '3', name: 'Code Reviewer', category: 'technical', is_active: false }
        ]);
      } catch (error) {
        console.error('Failed to load dashboard data:', error);
      } finally {
        setLoading(false);
      }
    };

    loadDashboardData();
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">
          Welcome back, {user?.display_name || user?.username}!
        </h1>
        <p className="text-gray-600">Here's what's happening with your AI bots today.</p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card>
          <CardContent className="p-6">
            <div className="flex items-center">
              <Bot className="h-8 w-8 text-blue-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600">Total Bots</p>
                <p className="text-2xl font-bold text-gray-900">{stats.bots}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center">
              <Zap className="h-8 w-8 text-green-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600">Workflows</p>
                <p className="text-2xl font-bold text-gray-900">{stats.workflows}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center">
              <BarChart3 className="h-8 w-8 text-purple-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600">API Calls</p>
                <p className="text-2xl font-bold text-gray-900">{stats.api_calls}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-6">
            <div className="flex items-center">
              <Shield className="h-8 w-8 text-orange-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600">Storage</p>
                <p className="text-2xl font-bold text-gray-900">{stats.storage_used}MB</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Recent Bots */}
      <Card>
        <CardHeader>
          <CardTitle>Recent Bots</CardTitle>
          <CardDescription>Your latest AI bot creations</CardDescription>
        </CardHeader>
        <CardContent>
          {recentBots.length > 0 ? (
            <div className="space-y-4">
              {recentBots.map((bot) => (
                <div key={bot.id} className="flex items-center justify-between p-4 border rounded-lg">
                  <div className="flex items-center space-x-4">
                    <Avatar>
                      <AvatarFallback>{bot.name.charAt(0)}</AvatarFallback>
                    </Avatar>
                    <div>
                      <h3 className="font-medium">{bot.name}</h3>
                      <p className="text-sm text-gray-600">{bot.category}</p>
                    </div>
                  </div>
                  <div className="flex items-center space-x-2">
                    <Badge variant={bot.is_active ? 'default' : 'secondary'}>
                      {bot.is_active ? 'Active' : 'Inactive'}
                    </Badge>
                    <Button variant="ghost" size="sm">
                      <Eye className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-8">
              <Bot className="h-12 w-12 text-gray-400 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-900 mb-2">No bots yet</h3>
              <p className="text-gray-600 mb-4">Create your first AI bot to get started</p>
              <Button>
                <Plus className="h-4 w-4 mr-2" />
                Create Bot
              </Button>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

// Bot Management Component
function BotManagement() {
  const [bots, setBots] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedBot, setSelectedBot] = useState(null);
  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [templates, setTemplates] = useState([]);

  useEffect(() => {
    loadBots();
    loadTemplates();
  }, []);

  const loadBots = async () => {
    try {
      // Demo data
      setBots([
        { 
          id: '1', 
          name: 'Customer Support Bot', 
          category: 'customer_service', 
          is_active: true,
          description: 'Helpful customer service assistant',
          ai_provider: 'openai',
          ai_model: 'gpt-3.5-turbo',
          usage_count: 156
        },
        { 
          id: '2', 
          name: 'Creative Writer', 
          category: 'creative', 
          is_active: true,
          description: 'AI assistant for creative writing',
          ai_provider: 'openai',
          ai_model: 'gpt-4',
          usage_count: 89
        },
        { 
          id: '3', 
          name: 'Code Reviewer', 
          category: 'technical', 
          is_active: false,
          description: 'Code review and optimization',
          ai_provider: 'anthropic',
          ai_model: 'claude-3-sonnet',
          usage_count: 23
        }
      ]);
    } catch (error) {
      console.error('Failed to load bots:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadTemplates = async () => {
    try {
      setTemplates([
        {
          id: 'customer_service',
          name: 'Customer Service Bot',
          description: 'Helpful customer support assistant',
          category: 'customer_service'
        },
        {
          id: 'creative_writer',
          name: 'Creative Writing Assistant',
          description: 'AI assistant for creative writing and storytelling',
          category: 'creative'
        },
        {
          id: 'code_reviewer',
          name: 'Code Review Assistant',
          description: 'AI assistant for code review and programming help',
          category: 'technical'
        }
      ]);
    } catch (error) {
      console.error('Failed to load templates:', error);
    }
  };

  const handleCreateFromTemplate = async (templateId, name) => {
    try {
      setShowCreateDialog(false);
      loadBots();
    } catch (error) {
      console.error('Failed to create bot:', error);
    }
  };

  const getCategoryIcon = (category) => {
    const icons = {
      customer_service: Headphones,
      creative: Palette,
      technical: Code,
      analytics: BarChart3,
      education: BookOpen,
      productivity: CheckCircle,
      entertainment: Smile,
      business: Briefcase
    };
    return icons[category] || Bot;
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">My Bots</h1>
          <p className="text-gray-600">Manage your AI bot collection</p>
        </div>
        <Dialog open={showCreateDialog} onOpenChange={setShowCreateDialog}>
          <DialogTrigger asChild>
            <Button>
              <Plus className="h-4 w-4 mr-2" />
              Create Bot
            </Button>
          </DialogTrigger>
          <DialogContent className="max-w-4xl">
            <DialogHeader>
              <DialogTitle>Create New Bot</DialogTitle>
              <DialogDescription>
                Choose a template to get started quickly
              </DialogDescription>
            </DialogHeader>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-4">
              {templates.map((template) => {
                const IconComponent = getCategoryIcon(template.category);
                return (
                  <Card key={template.id} className="cursor-pointer hover:shadow-md transition-shadow">
                    <CardContent className="p-4">
                      <div className="flex items-start space-x-3">
                        <IconComponent className="h-8 w-8 text-blue-600 mt-1" />
                        <div className="flex-1">
                          <h3 className="font-medium text-gray-900">{template.name}</h3>
                          <p className="text-sm text-gray-600 mt-1">{template.description}</p>
                          <div className="flex items-center justify-between mt-3">
                            <Badge variant="secondary">{template.category}</Badge>
                            <Button 
                              size="sm"
                              onClick={() => handleCreateFromTemplate(template.id, template.name)}
                            >
                              Use Template
                            </Button>
                          </div>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                );
              })}
            </div>
          </DialogContent>
        </Dialog>
      </div>

      {bots.length > 0 ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {bots.map((bot) => {
            const IconComponent = getCategoryIcon(bot.category);
            return (
              <Card key={bot.id} className="hover:shadow-md transition-shadow">
                <CardContent className="p-6">
                  <div className="flex items-start justify-between mb-4">
                    <div className="flex items-center space-x-3">
                      <IconComponent className="h-8 w-8 text-blue-600" />
                      <div>
                        <h3 className="font-medium text-gray-900">{bot.name}</h3>
                        <p className="text-sm text-gray-600">{bot.category}</p>
                      </div>
                    </div>
                    <Badge variant={bot.is_active ? 'default' : 'secondary'}>
                      {bot.is_active ? 'Active' : 'Inactive'}
                    </Badge>
                  </div>
                  
                  <p className="text-sm text-gray-600 mb-4 line-clamp-2">
                    {bot.description || 'No description available'}
                  </p>
                  
                  <div className="flex items-center justify-between text-sm text-gray-500 mb-4">
                    <span>{bot.ai_provider}/{bot.ai_model}</span>
                    <span>{bot.usage_count || 0} uses</span>
                  </div>
                  
                  <div className="flex items-center space-x-2">
                    <Button variant="outline" size="sm" className="flex-1">
                      <Play className="h-4 w-4 mr-1" />
                      Test
                    </Button>
                    <Button variant="outline" size="sm">
                      <Edit className="h-4 w-4" />
                    </Button>
                    <Button variant="outline" size="sm">
                      <Copy className="h-4 w-4" />
                    </Button>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      ) : (
        <div className="text-center py-12">
          <Bot className="h-16 w-16 text-gray-400 mx-auto mb-4" />
          <h3 className="text-xl font-medium text-gray-900 mb-2">No bots yet</h3>
          <p className="text-gray-600 mb-6">Create your first AI bot to get started with automation</p>
          <Button onClick={() => setShowCreateDialog(true)}>
            <Plus className="h-4 w-4 mr-2" />
            Create Your First Bot
          </Button>
        </div>
      )}
    </div>
  );
}

// Marketplace Component
function Marketplace() {
  const [marketplaceBots, setMarketplaceBots] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('all');

  useEffect(() => {
    loadMarketplaceBots();
  }, []);

  const loadMarketplaceBots = async () => {
    try {
      // Demo marketplace data
      const demoData = [
        {
          id: '1',
          title: 'Customer Support Pro',
          short_description: 'Advanced customer service bot with multilingual support',
          category: 'customer_service',
          is_free: false,
          price: 1999,
          rating_average: 4.8,
          rating_count: 156,
          download_count: 1250,
          creator: { username: 'supportpro', display_name: 'Support Pro', is_verified: true }
        },
        {
          id: '2',
          title: 'Creative Story Writer',
          short_description: 'AI assistant for creative writing and storytelling',
          category: 'creative',
          is_free: true,
          price: 0,
          rating_average: 4.9,
          rating_count: 234,
          download_count: 2100,
          creator: { username: 'storymaster', display_name: 'Story Master', is_verified: true }
        },
        {
          id: '3',
          title: 'Code Review Assistant',
          short_description: 'Professional code review and optimization suggestions',
          category: 'technical',
          is_free: false,
          price: 999,
          rating_average: 4.6,
          rating_count: 89,
          download_count: 567,
          creator: { username: 'codeexpert', display_name: 'Code Expert', is_verified: false }
        },
        {
          id: '4',
          title: 'Data Analytics Pro',
          short_description: 'Advanced data analysis and visualization assistant',
          category: 'analytics',
          is_free: false,
          price: 2999,
          rating_average: 4.7,
          rating_count: 123,
          download_count: 890,
          creator: { username: 'datamaster', display_name: 'Data Master', is_verified: true }
        },
        {
          id: '5',
          title: 'Language Tutor',
          short_description: 'Interactive language learning and practice bot',
          category: 'education',
          is_free: true,
          price: 0,
          rating_average: 4.5,
          rating_count: 67,
          download_count: 1456,
          creator: { username: 'edubot', display_name: 'EduBot', is_verified: false }
        },
        {
          id: '6',
          title: 'Business Consultant',
          short_description: 'Strategic business advice and planning assistant',
          category: 'business',
          is_free: false,
          price: 4999,
          rating_average: 4.9,
          rating_count: 45,
          download_count: 234,
          creator: { username: 'bizexpert', display_name: 'Business Expert', is_verified: true }
        }
      ];
      setMarketplaceBots(demoData);
    } catch (error) {
      console.error('Failed to load marketplace bots:', error);
    } finally {
      setLoading(false);
    }
  };

  const getCategoryIcon = (category) => {
    const icons = {
      customer_service: Headphones,
      creative: Palette,
      technical: Code,
      analytics: BarChart3,
      education: BookOpen,
      productivity: CheckCircle,
      entertainment: Smile,
      business: Briefcase
    };
    return icons[category] || Bot;
  };

  const filteredBots = marketplaceBots.filter(bot => {
    const matchesSearch = bot.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         bot.short_description.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesCategory = selectedCategory === 'all' || bot.category === selectedCategory;
    return matchesSearch && matchesCategory;
  });

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Bot Marketplace</h1>
        <p className="text-gray-600">Discover and download AI bots created by the community</p>
      </div>

      {/* Search and Filters */}
      <div className="flex flex-col sm:flex-row gap-4">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 h-4 w-4" />
          <Input
            placeholder="Search bots..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="pl-10"
          />
        </div>
        <Select value={selectedCategory} onValueChange={setSelectedCategory}>
          <SelectTrigger className="w-full sm:w-48">
            <SelectValue placeholder="Category" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Categories</SelectItem>
            <SelectItem value="customer_service">Customer Service</SelectItem>
            <SelectItem value="creative">Creative</SelectItem>
            <SelectItem value="technical">Technical</SelectItem>
            <SelectItem value="analytics">Analytics</SelectItem>
            <SelectItem value="education">Education</SelectItem>
            <SelectItem value="productivity">Productivity</SelectItem>
            <SelectItem value="entertainment">Entertainment</SelectItem>
            <SelectItem value="business">Business</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {/* Bot Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {filteredBots.map((bot) => {
          const IconComponent = getCategoryIcon(bot.category);
          return (
            <Card key={bot.id} className="hover:shadow-lg transition-shadow">
              <CardContent className="p-6">
                <div className="flex items-start justify-between mb-4">
                  <div className="flex items-center space-x-3">
                    <IconComponent className="h-8 w-8 text-blue-600" />
                    <div>
                      <h3 className="font-medium text-gray-900">{bot.title}</h3>
                      <p className="text-sm text-gray-600">{bot.category}</p>
                    </div>
                  </div>
                  <Badge variant={bot.is_free ? 'secondary' : 'default'}>
                    {bot.is_free ? 'Free' : `$${(bot.price / 100).toFixed(2)}`}
                  </Badge>
                </div>
                
                <p className="text-sm text-gray-600 mb-4 line-clamp-2">
                  {bot.short_description}
                </p>
                
                <div className="flex items-center justify-between text-sm text-gray-500 mb-4">
                  <div className="flex items-center space-x-1">
                    <Star className="h-4 w-4 fill-yellow-400 text-yellow-400" />
                    <span>{bot.rating_average}</span>
                    <span>({bot.rating_count})</span>
                  </div>
                  <div className="flex items-center space-x-1">
                    <Download className="h-4 w-4" />
                    <span>{bot.download_count}</span>
                  </div>
                </div>
                
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center space-x-2">
                    <Avatar className="h-6 w-6">
                      <AvatarFallback className="text-xs">
                        {bot.creator.display_name.charAt(0)}
                      </AvatarFallback>
                    </Avatar>
                    <span className="text-sm text-gray-600">{bot.creator.display_name}</span>
                    {bot.creator.is_verified && (
                      <Badge variant="outline" className="text-xs">Verified</Badge>
                    )}
                  </div>
                </div>
                
                <div className="flex items-center space-x-2">
                  <Button className="flex-1">
                    <Download className="h-4 w-4 mr-1" />
                    {bot.is_free ? 'Download' : 'Purchase'}
                  </Button>
                  <Button variant="outline" size="sm">
                    <Eye className="h-4 w-4" />
                  </Button>
                  <Button variant="outline" size="sm">
                    <Heart className="h-4 w-4" />
                  </Button>
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {filteredBots.length === 0 && (
        <div className="text-center py-12">
          <Search className="h-16 w-16 text-gray-400 mx-auto mb-4" />
          <h3 className="text-xl font-medium text-gray-900 mb-2">No bots found</h3>
          <p className="text-gray-600">Try adjusting your search or filters</p>
        </div>
      )}
    </div>
  );
}

// Settings Component
function Settings() {
  const { user, logout } = useAuth();
  const [subscription, setSubscription] = useState({ tier: 'free' });
  const [plans, setPlans] = useState({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadSubscriptionData();
  }, []);

  const loadSubscriptionData = async () => {
    try {
      // Demo subscription data
      setSubscription({ tier: 'free' });
      setPlans({
        free: {
          name: 'Free',
          price_monthly: 0,
          features: ['3 AI Bots', '5 Workflows', '1,000 API calls/month', '100MB Storage', 'Community Support']
        },
        pro: {
          name: 'Pro',
          price_monthly: 2900,
          features: ['25 AI Bots', '50 Workflows', '10,000 API calls/month', '1GB Storage', 'Priority Support', 'Advanced Analytics'],
          popular: true
        },
        enterprise: {
          name: 'Enterprise',
          price_monthly: 9900,
          features: ['Unlimited AI Bots', 'Unlimited Workflows', 'Unlimited API calls', 'Unlimited Storage', 'Dedicated Support', 'Custom Integrations']
        }
      });
    } catch (error) {
      console.error('Failed to load subscription data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleUpgrade = async (tier) => {
    try {
      console.log('Upgrading to:', tier);
      loadSubscriptionData();
    } catch (error) {
      console.error('Failed to upgrade subscription:', error);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Settings</h1>
        <p className="text-gray-600">Manage your account and subscription</p>
      </div>

      <Tabs defaultValue="profile" className="space-y-6">
        <TabsList>
          <TabsTrigger value="profile">Profile</TabsTrigger>
          <TabsTrigger value="subscription">Subscription</TabsTrigger>
          <TabsTrigger value="security">Security</TabsTrigger>
        </TabsList>

        <TabsContent value="profile" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Profile Information</CardTitle>
              <CardDescription>Update your personal information</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="first_name">First Name</Label>
                  <Input id="first_name" defaultValue={user?.first_name || ''} />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="last_name">Last Name</Label>
                  <Input id="last_name" defaultValue={user?.last_name || ''} />
                </div>
              </div>
              <div className="space-y-2">
                <Label htmlFor="email">Email</Label>
                <Input id="email" type="email" defaultValue={user?.email || ''} />
              </div>
              <div className="space-y-2">
                <Label htmlFor="bio">Bio</Label>
                <Textarea id="bio" defaultValue={user?.bio || ''} />
              </div>
              <Button>Save Changes</Button>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="subscription" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Current Subscription</CardTitle>
              <CardDescription>
                You are currently on the {subscription?.tier || 'free'} plan
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                {Object.entries(plans).map(([tier, plan]) => (
                  <Card key={tier} className={`relative ${subscription?.tier === tier ? 'ring-2 ring-blue-500' : ''}`}>
                    <CardContent className="p-6">
                      {plan.popular && (
                        <Badge className="absolute -top-2 left-1/2 transform -translate-x-1/2">
                          Popular
                        </Badge>
                      )}
                      <div className="text-center mb-4">
                        <h3 className="text-lg font-semibold">{plan.name}</h3>
                        <div className="text-3xl font-bold">
                          ${plan.price_monthly / 100}
                          <span className="text-sm font-normal text-gray-600">/month</span>
                        </div>
                      </div>
                      <ul className="space-y-2 mb-6">
                        {plan.features.map((feature, index) => (
                          <li key={index} className="flex items-center text-sm">
                            <CheckCircle className="h-4 w-4 text-green-500 mr-2" />
                            {feature}
                          </li>
                        ))}
                      </ul>
                      {subscription?.tier === tier ? (
                        <Button disabled className="w-full">Current Plan</Button>
                      ) : (
                        <Button 
                          onClick={() => handleUpgrade(tier)}
                          className="w-full"
                          variant={tier === 'free' ? 'outline' : 'default'}
                        >
                          {tier === 'free' ? 'Downgrade' : 'Upgrade'}
                        </Button>
                      )}
                    </CardContent>
                  </Card>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="security" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Security Settings</CardTitle>
              <CardDescription>Manage your account security</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="current_password">Current Password</Label>
                <Input id="current_password" type="password" />
              </div>
              <div className="space-y-2">
                <Label htmlFor="new_password">New Password</Label>
                <Input id="new_password" type="password" />
              </div>
              <div className="space-y-2">
                <Label htmlFor="confirm_password">Confirm New Password</Label>
                <Input id="confirm_password" type="password" />
              </div>
              <Button>Change Password</Button>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Account Actions</CardTitle>
              <CardDescription>Manage your account</CardDescription>
            </CardHeader>
            <CardContent>
              <Button variant="destructive" onClick={logout}>
                <LogOut className="h-4 w-4 mr-2" />
                Sign Out
              </Button>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}

// Main Layout Component
function Layout({ children }) {
  const { user, logout } = useAuth();
  const [currentPage, setCurrentPage] = useState('dashboard');
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const navigation = [
    { id: 'dashboard', name: 'Dashboard', icon: BarChart3 },
    { id: 'bots', name: 'My Bots', icon: Bot },
    { id: 'marketplace', name: 'Marketplace', icon: Globe },
    { id: 'workflows', name: 'Workflows', icon: Zap },
    { id: 'community', name: 'Community', icon: Users },
    { id: 'settings', name: 'Settings', icon: Settings },
  ];

  const renderContent = () => {
    switch (currentPage) {
      case 'dashboard':
        return <Dashboard />;
      case 'bots':
        return <BotManagement />;
      case 'marketplace':
        return <Marketplace />;
      case 'settings':
        return <Settings />;
      default:
        return <Dashboard />;
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Mobile sidebar */}
      <div className={`fixed inset-0 z-50 lg:hidden ${sidebarOpen ? 'block' : 'hidden'}`}>
        <div className="fixed inset-0 bg-gray-600 bg-opacity-75" onClick={() => setSidebarOpen(false)} />
        <div className="fixed inset-y-0 left-0 flex w-64 flex-col bg-white">
          <div className="flex h-16 items-center justify-between px-4">
            <div className="flex items-center">
              <Bot className="h-8 w-8 text-blue-600" />
              <span className="ml-2 text-xl font-bold text-gray-900">AdoptAI</span>
            </div>
            <Button variant="ghost" size="sm" onClick={() => setSidebarOpen(false)}>
              <X className="h-5 w-5" />
            </Button>
          </div>
          <nav className="flex-1 space-y-1 px-2 py-4">
            {navigation.map((item) => {
              const Icon = item.icon;
              return (
                <button
                  key={item.id}
                  onClick={() => {
                    setCurrentPage(item.id);
                    setSidebarOpen(false);
                  }}
                  className={`group flex w-full items-center rounded-md px-2 py-2 text-sm font-medium ${
                    currentPage === item.id
                      ? 'bg-blue-100 text-blue-900'
                      : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
                  }`}
                >
                  <Icon className="mr-3 h-5 w-5" />
                  {item.name}
                </button>
              );
            })}
          </nav>
        </div>
      </div>

      {/* Desktop sidebar */}
      <div className="hidden lg:fixed lg:inset-y-0 lg:flex lg:w-64 lg:flex-col">
        <div className="flex flex-col flex-grow bg-white border-r border-gray-200">
          <div className="flex h-16 items-center px-4">
            <Bot className="h-8 w-8 text-blue-600" />
            <span className="ml-2 text-xl font-bold text-gray-900">AdoptAI</span>
          </div>
          <nav className="flex-1 space-y-1 px-2 py-4">
            {navigation.map((item) => {
              const Icon = item.icon;
              return (
                <button
                  key={item.id}
                  onClick={() => setCurrentPage(item.id)}
                  className={`group flex w-full items-center rounded-md px-2 py-2 text-sm font-medium ${
                    currentPage === item.id
                      ? 'bg-blue-100 text-blue-900'
                      : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
                  }`}
                >
                  <Icon className="mr-3 h-5 w-5" />
                  {item.name}
                </button>
              );
            })}
          </nav>
        </div>
      </div>

      {/* Main content */}
      <div className="lg:pl-64">
        {/* Top bar */}
        <div className="sticky top-0 z-40 flex h-16 shrink-0 items-center gap-x-4 border-b border-gray-200 bg-white px-4 shadow-sm sm:gap-x-6 sm:px-6 lg:px-8">
          <Button
            variant="ghost"
            size="sm"
            className="lg:hidden"
            onClick={() => setSidebarOpen(true)}
          >
            <Menu className="h-5 w-5" />
          </Button>

          <div className="flex flex-1 gap-x-4 self-stretch lg:gap-x-6">
            <div className="flex flex-1" />
            <div className="flex items-center gap-x-4 lg:gap-x-6">
              <Button variant="ghost" size="sm">
                <Bell className="h-5 w-5" />
              </Button>
              
              <div className="hidden lg:block lg:h-6 lg:w-px lg:bg-gray-200" />
              
              <div className="flex items-center gap-x-2">
                <Avatar>
                  <AvatarFallback>
                    {user?.display_name?.charAt(0) || user?.username?.charAt(0) || 'U'}
                  </AvatarFallback>
                </Avatar>
                <div className="hidden lg:block">
                  <p className="text-sm font-medium text-gray-900">
                    {user?.display_name || user?.username}
                  </p>
                  <p className="text-xs text-gray-600 capitalize">
                    {user?.subscription_tier || 'free'} Plan
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Page content */}
        <main className="py-10">
          <div className="px-4 sm:px-6 lg:px-8">
            {renderContent()}
          </div>
        </main>
      </div>
    </div>
  );
}

// Main App Component
function App() {
  return (
    <AuthProvider>
      <Router>
        <AppContent />
      </Router>
    </AuthProvider>
  );
}

function AppContent() {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <Routes>
      <Route path="/login" element={!user ? <LoginPage /> : <Navigate to="/" />} />
      <Route path="/*" element={user ? <Layout /> : <Navigate to="/login" />} />
    </Routes>
  );
}

export default App
