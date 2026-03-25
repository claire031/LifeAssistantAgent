import React, { useState, useEffect } from 'react';
import { Calendar, Clock, Activity, Car, Utensils, AlertCircle, Heart } from 'lucide-react';
import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

function App() {
  const [prompt, setPrompt] = useState('');
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [reasoningHistory, setReasoningHistory] = useState([]);
  const [showReasoning, setShowReasoning] = useState(false);
  const [horizon, setHorizon] = useState('week');
  const [useReact, setUseReact] = useState(true);

  const categoryIcons = {
    '运动': <Activity className="w-5 h-5 text-blue-500" />,
    '饮食': <Utensils className="w-5 h-5 text-green-500" />,
    '交通': <Car className="w-5 h-5 text-orange-500" />,
    '情感': <Heart className="w-5 h-5 text-pink-500" />,
    '其他': <Calendar className="w-5 h-5 text-gray-500" />
  };

  const categoryColors = {
    '运动': 'bg-blue-50 border-blue-200',
    '饮食': 'bg-green-50 border-green-200',
    '交通': 'bg-orange-50 border-orange-200',
    '情感': 'bg-pink-50 border-pink-200',
    '其他': 'bg-gray-50 border-gray-200'
  };

  const handleGeneratePlan = async () => {
    if (!prompt.trim()) {
      setError('请输入您的需求');
      return;
    }

    setLoading(true);
    setError(null);
    setReasoningHistory([]);

    try {
      const response = await axios.post(`${API_BASE_URL}/api/plan`, {
        prompt,
        horizon,
        use_react: useReact,
        max_iterations: 5
      });

      setEvents(response.data.events || []);

      if (response.data.reasoning_history) {
        setReasoningHistory(response.data.reasoning_history);
        setShowReasoning(true);
      }

      if (response.data.error_message) {
        setError(response.data.error_message);
      }
    } catch (err) {
      setError(err.response?.data?.detail || '生成计划失败，请重试');
      console.error('Error generating plan:', err);
    } finally {
      setLoading(false);
    }
  };

  const formatDateTime = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleString('zh-CN', {
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const getStepIcon = (type) => {
    switch (type) {
      case 'thought':
        return '💭';
      case 'action':
        return '🔧';
      case 'observation':
        return '👁️';
      case 'answer':
        return '✅';
      case 'error':
        return '❌';
      default:
        return '📝';
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      {/* Header */}
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 py-6 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <Calendar className="w-8 h-8 text-indigo-600" />
              <h1 className="text-3xl font-bold text-gray-900">
                生活助理智能体 v2.0
              </h1>
            </div>
            <div className="flex items-center space-x-4">
              <label className="flex items-center space-x-2 text-sm">
                <input
                  type="checkbox"
                  checked={useReact}
                  onChange={(e) => setUseReact(e.target.checked)}
                  className="rounded text-indigo-600"
                />
                <span>显式推理</span>
              </label>
              <select
                value={horizon}
                onChange={(e) => setHorizon(e.target.value)}
                className="rounded-lg border-gray-300 text-sm"
              >
                <option value="day">单日</option>
                <option value="week">一周</option>
                <option value="month">一月</option>
                <option value="quarter">一季度</option>
              </select>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 py-8 sm:px-6 lg:px-8">
        {/* Input Section */}
        <div className="bg-white rounded-xl shadow-lg p-6 mb-8">
          <label className="block text-sm font-medium text-gray-700 mb-2">
            请描述您的需求
          </label>
          <textarea
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="例如：明天早上7点晨跑30分钟，中午吃减脂餐，下午3点开车去机场，晚上陪我聊聊天..."
            className="w-full h-32 px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-transparent resize-none"
          />

          <div className="mt-4 flex items-center justify-between">
            <button
              onClick={handleGeneratePlan}
              disabled={loading}
              className="px-6 py-3 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors font-medium"
            >
              {loading ? '生成中...' : '生成日程'}
            </button>

            {events.length > 0 && (
              <div className="text-sm text-gray-600">
                共生成 <span className="font-semibold text-indigo-600">{events.length}</span> 个事件
              </div>
            )}
          </div>

          {error && (
            <div className="mt-4 p-4 bg-red-50 border border-red-200 rounded-lg flex items-start space-x-2">
              <AlertCircle className="w-5 h-5 text-red-500 flex-shrink-0 mt-0.5" />
              <p className="text-sm text-red-700">{error}</p>
            </div>
          )}
        </div>

        {/* Reasoning Process */}
        {showReasoning && reasoningHistory.length > 0 && (
          <div className="bg-white rounded-xl shadow-lg p-6 mb-8">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-semibold text-gray-900">推理过程</h2>
              <button
                onClick={() => setShowReasoning(!showReasoning)}
                className="text-sm text-indigo-600 hover:text-indigo-700"
              >
                {showReasoning ? '隐藏' : '显示'}
              </button>
            </div>

            <div className="space-y-3">
              {reasoningHistory.map((step, index) => (
                <div
                  key={index}
                  className={`p-4 rounded-lg border-l-4 ${
                    step.type === 'error'
                      ? 'bg-red-50 border-red-500'
                      : step.type === 'answer'
                      ? 'bg-green-50 border-green-500'
                      : 'bg-gray-50 border-gray-300'
                  }`}
                >
                  <div className="flex items-start space-x-3">
                    <span className="text-2xl">{getStepIcon(step.type)}</span>
                    <div className="flex-1">
                      <div className="text-sm font-medium text-gray-700 mb-1">
                        步骤 {step.step} - {step.type}
                      </div>
                      <div className="text-sm text-gray-600 whitespace-pre-wrap">
                        {step.content}
                      </div>
                      {step.metadata && (
                        <div className="mt-2 text-xs text-gray-500">
                          {JSON.stringify(step.metadata, null, 2)}
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Events List */}
        {events.length > 0 && (
          <div className="bg-white rounded-xl shadow-lg p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">生成的日程</h2>

            <div className="space-y-3">
              {events.map((event, index) => (
                <div
                  key={index}
                  className={`p-4 rounded-lg border ${categoryColors[event.category] || categoryColors['其他']}`}
                >
                  <div className="flex items-start space-x-3">
                    <div className="flex-shrink-0 mt-1">
                      {categoryIcons[event.category] || categoryIcons['其他']}
                    </div>

                    <div className="flex-1 min-w-0">
                      <div className="flex items-center justify-between mb-2">
                        <h3 className="text-lg font-medium text-gray-900">
                          {event.title}
                        </h3>
                        <span className="px-2 py-1 text-xs font-medium rounded-full bg-white">
                          {event.category}
                        </span>
                      </div>

                      <div className="flex items-center space-x-4 text-sm text-gray-600 mb-2">
                        <div className="flex items-center space-x-1">
                          <Clock className="w-4 h-4" />
                          <span>{formatDateTime(event.start_time)}</span>
                        </div>
                        {event.duration_minutes && (
                          <span>· {event.duration_minutes} 分钟</span>
                        )}
                        {event.reminder_minutes_before && (
                          <span>· 提前 {event.reminder_minutes_before} 分钟提醒</span>
                        )}
                      </div>

                      {event.details && (
                        <p className="text-sm text-gray-700 mb-2">{event.details}</p>
                      )}

                      {event.notes && (
                        <p className="text-xs text-gray-500 italic">{event.notes}</p>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Empty State */}
        {!loading && events.length === 0 && !error && (
          <div className="bg-white rounded-xl shadow-lg p-12 text-center">
            <Calendar className="w-16 h-16 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">
              开始规划您的日程
            </h3>
            <p className="text-gray-600">
              输入您的需求，让AI助手帮您生成结构化的日程安排
            </p>
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="max-w-7xl mx-auto px-4 py-6 sm:px-6 lg:px-8 text-center text-sm text-gray-600">
        <p>LifeAssistantAgent v2.0 - Powered by ReAct Reasoning & Multi-Agent System</p>
      </footer>
    </div>
  );
}

export default App;
