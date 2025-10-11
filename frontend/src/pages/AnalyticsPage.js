import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { ArrowRight, TrendingUp, Clock, Target, Award } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const COLOR_LABELS = {
  red: 'عمل',
  blue: 'شخصي',
  green: 'صحة',
  yellow: 'تعليم',
  purple: 'هوايات',
};

const AnalyticsPage = () => {
  const { getAuthHeader } = useAuth();
  const navigate = useNavigate();
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchAnalytics();
  }, []);

  const fetchAnalytics = async () => {
    try {
      const response = await axios.get(`${API}/analytics/summary`, {
        headers: getAuthHeader()
      });
      setAnalytics(response.data);
    } catch (error) {
      console.error('Failed to fetch analytics:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-gray-600">جاري التحميل...</div>
      </div>
    );
  }

  if (!analytics) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-gray-600">حدث خطأ في تحميل البيانات</div>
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
            <h1 className="text-2xl font-bold text-gray-800">التحليلات والإحصائيات</h1>
            <p className="text-sm text-gray-600">تتبع تقدمك وإنتاجيتك</p>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-4xl mx-auto px-4 py-8">
        {/* Summary Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          <div className="bg-white rounded-xl shadow-sm p-6">
            <div className="flex items-center justify-between mb-2">
              <Target className="text-blue-600" size={24} />
              <span className="text-2xl font-bold text-gray-800">
                {analytics.total_completed}
              </span>
            </div>
            <p className="text-sm text-gray-600">إجمالي المهام المنجزة</p>
          </div>

          <div className="bg-white rounded-xl shadow-sm p-6">
            <div className="flex items-center justify-between mb-2">
              <Clock className="text-purple-600" size={24} />
              <span className="text-2xl font-bold text-gray-800">
                {analytics.total_focus_hours}
              </span>
            </div>
            <p className="text-sm text-gray-600">ساعات التركيز الكلية</p>
          </div>

          <div className="bg-white rounded-xl shadow-sm p-6">
            <div className="flex items-center justify-between mb-2">
              <TrendingUp className="text-green-600" size={24} />
              <span className="text-2xl font-bold text-gray-800">
                {analytics.week_completed}
              </span>
            </div>
            <p className="text-sm text-gray-600">مهام هذا الأسبوع</p>
          </div>

          <div className="bg-white rounded-xl shadow-sm p-6">
            <div className="flex items-center justify-between mb-2">
              <Award className="text-yellow-600" size={24} />
              <span className="text-2xl font-bold text-gray-800">
                {analytics.avg_daily_tasks}
              </span>
            </div>
            <p className="text-sm text-gray-600">متوسط المهام اليومية</p>
          </div>
        </div>

        {/* Today's Performance */}
        <div className="bg-white rounded-xl shadow-sm p-6 mb-8">
          <h2 className="text-xl font-bold text-gray-800 mb-4">أداء اليوم</h2>
          <div className="grid grid-cols-2 gap-4">
            <div className="p-4 bg-blue-50 rounded-lg">
              <p className="text-3xl font-bold text-blue-600 mb-1">
                {analytics.today_completed}
              </p>
              <p className="text-sm text-gray-600">مهام منجزة اليوم</p>
            </div>
            <div className="p-4 bg-purple-50 rounded-lg">
              <p className="text-3xl font-bold text-purple-600 mb-1">
                {analytics.today_focus_minutes}
              </p>
              <p className="text-sm text-gray-600">دقائق التركيز اليوم</p>
            </div>
          </div>
        </div>

        {/* Color Distribution */}
        <div className="bg-white rounded-xl shadow-sm p-6">
          <h2 className="text-xl font-bold text-gray-800 mb-4">
            توزيع المهام حسب الفئة
          </h2>
          <div className="space-y-3">
            {Object.entries(analytics.color_distribution).map(([color, count]) => {
              const percentage = (count / analytics.total_completed) * 100;
              const colorClasses = {
                red: 'bg-red-500',
                blue: 'bg-blue-500',
                green: 'bg-green-500',
                yellow: 'bg-yellow-500',
                purple: 'bg-purple-500',
              };

              return (
                <div key={color} className="flex items-center gap-3">
                  <div className="w-24 text-sm text-gray-600">
                    {COLOR_LABELS[color] || color}
                  </div>
                  <div className="flex-1 bg-gray-100 rounded-full h-8 overflow-hidden">
                    <div
                      className={`h-full ${colorClasses[color] || 'bg-blue-500'} flex items-center justify-end px-3 transition-all duration-500`}
                      style={{ width: `${percentage}%` }}
                    >
                      <span className="text-white text-xs font-medium">
                        {count}
                      </span>
                    </div>
                  </div>
                  <div className="w-16 text-sm text-gray-600 text-left">
                    {percentage.toFixed(0)}%
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Motivational Message */}
        {analytics.today_completed >= 5 && (
          <div className="mt-8 bg-gradient-to-r from-blue-500 to-purple-500 rounded-xl shadow-lg p-6 text-white text-center">
            <Award size={48} className="mx-auto mb-3" />
            <h3 className="text-2xl font-bold mb-2">إنجاز رائع!</h3>
            <p className="text-blue-50">
              لقد أنجزت {analytics.today_completed} مهام اليوم. استمر في العمل الرائع! 🎉
            </p>
          </div>
        )}
      </main>
    </div>
  );
};

export default AnalyticsPage;
