import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { ArrowRight, CheckCircle2, Clock } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const COLOR_OPTIONS = {
  red: { label: 'عمل', color: 'bg-red-500' },
  blue: { label: 'شخصي', color: 'bg-blue-500' },
  green: { label: 'صحة', color: 'bg-green-500' },
  yellow: { label: 'تعليم', color: 'bg-yellow-500' },
  purple: { label: 'هوايات', color: 'bg-purple-500' },
};

const CompletedPage = () => {
  const { user, getAuthHeader } = useAuth();
  const navigate = useNavigate();
  const [completedTasks, setCompletedTasks] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchCompletedTasks();
  }, []);

  const fetchCompletedTasks = async () => {
    try {
      const response = await axios.get(`${API}/tasks/completed`, {
        headers: getAuthHeader()
      });
      setCompletedTasks(response.data);
    } catch (error) {
      console.error('Failed to fetch completed tasks:', error);
    } finally {
      setLoading(false);
    }
  };

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    const today = new Date();
    const yesterday = new Date(today);
    yesterday.setDate(yesterday.getDate() - 1);

    if (date.toDateString() === today.toDateString()) {
      return 'اليوم';
    } else if (date.toDateString() === yesterday.toDateString()) {
      return 'أمس';
    }

    return date.toLocaleDateString('ar-SA', {
      year: 'numeric',
      month: 'long',
      day: 'numeric'
    });
  };

  const formatTime = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleTimeString('ar-SA', {
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const getColorClass = (color) => {
    return COLOR_OPTIONS[color]?.color || 'bg-blue-500';
  };

  const groupTasksByDate = () => {
    const grouped = {};
    completedTasks.forEach(task => {
      const dateKey = formatDate(task.completed_at);
      if (!grouped[dateKey]) {
        grouped[dateKey] = [];
      }
      grouped[dateKey].push(task);
    });
    return grouped;
  };

  const groupedTasks = groupTasksByDate();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-gray-600">جاري التحميل...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm">
        <div className="max-w-4xl mx-auto px-4 py-4">
          <button
            onClick={() => navigate('/')}
            className="flex items-center gap-2 text-gray-600 hover:text-gray-800 mb-2"
          >
            <ArrowRight size={20} />
            <span>رجوع</span>
          </button>
          <div>
            <h1 className="text-2xl font-bold text-gray-800">سجل الإنجاز</h1>
            <p className="text-sm text-gray-600">
              {completedTasks.length} مهمة منجزة
            </p>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-4xl mx-auto px-4 py-8">
        {completedTasks.length === 0 ? (
          <div className="text-center py-16">
            <CheckCircle2 size={64} className="mx-auto text-gray-300 mb-4" />
            <p className="text-gray-500">لم تنجز أي مهمة بعد</p>
          </div>
        ) : (
          <div className="space-y-8">
            {Object.entries(groupedTasks).map(([date, tasks]) => (
              <div key={date}>
                <h3 className="text-lg font-semibold text-gray-700 mb-4">
                  {date}
                </h3>
                <div className="space-y-3">
                  {tasks.map((task) => (
                    <div
                      key={task.id}
                      className="bg-white rounded-xl shadow-sm hover:shadow-md transition-shadow p-4 flex items-center gap-3"
                    >
                      {/* Checkmark */}
                      <div className="flex-shrink-0">
                        <CheckCircle2 size={24} className="text-green-500" />
                      </div>

                      {/* Color Indicator */}
                      <div className={`w-1 h-12 rounded-full ${getColorClass(task.color_tag)}`}></div>

                      {/* Task Content */}
                      <div className="flex-1">
                        <p className="text-gray-800 font-medium line-through">
                          {task.title}
                        </p>
                        <p className="text-sm text-gray-500 mt-1">
                          {formatTime(task.completed_at)}
                        </p>
                      </div>

                      {/* Category Label */}
                      <div className={`px-3 py-1 rounded-full text-xs text-white ${getColorClass(task.color_tag)}`}>
                        {COLOR_OPTIONS[task.color_tag]?.label || task.color_tag}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
};

export default CompletedPage;
