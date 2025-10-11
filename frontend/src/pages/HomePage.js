import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import axios from 'axios';
import { Plus, CheckCircle2, Circle, Trash2, Clock, Menu } from 'lucide-react';
import PomodoroTimer from '../components/PomodoroTimer';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const COLOR_OPTIONS = [
  { value: 'red', label: 'عمل', color: 'bg-red-500', hover: 'hover:bg-red-600' },
  { value: 'blue', label: 'شخصي', color: 'bg-blue-500', hover: 'hover:bg-blue-600' },
  { value: 'green', label: 'صحة', color: 'bg-green-500', hover: 'hover:bg-green-600' },
  { value: 'yellow', label: 'تعليم', color: 'bg-yellow-500', hover: 'hover:bg-yellow-600' },
  { value: 'purple', label: 'هوايات', color: 'bg-purple-500', hover: 'hover:bg-purple-600' },
];

const HomePage = () => {
  const { user, logout, getAuthHeader } = useAuth();
  const [tasks, setTasks] = useState([]);
  const [newTaskTitle, setNewTaskTitle] = useState('');
  const [selectedColor, setSelectedColor] = useState('blue');
  const [loading, setLoading] = useState(true);
  const [showAddForm, setShowAddForm] = useState(false);
  const [selectedTask, setSelectedTask] = useState(null);

  useEffect(() => {
    fetchTasks();
  }, []);

  const fetchTasks = async () => {
    try {
      const response = await axios.get(`${API}/tasks/today`, {
        headers: getAuthHeader()
      });
      setTasks(response.data);
    } catch (error) {
      console.error('Failed to fetch tasks:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleAddTask = async (e) => {
    e.preventDefault();
    if (!newTaskTitle.trim()) return;

    try {
      const response = await axios.post(
        `${API}/tasks`,
        {
          title: newTaskTitle,
          color_tag: selectedColor
        },
        { headers: getAuthHeader() }
      );
      setTasks([...tasks, response.data]);
      setNewTaskTitle('');
      setShowAddForm(false);
    } catch (error) {
      console.error('Failed to add task:', error);
    }
  };

  const handleCompleteTask = async (taskId) => {
    try {
      await axios.patch(
        `${API}/tasks/${taskId}/complete`,
        {},
        { headers: getAuthHeader() }
      );
      setTasks(tasks.filter(task => task.id !== taskId));
    } catch (error) {
      console.error('Failed to complete task:', error);
    }
  };

  const handleDeleteTask = async (taskId) => {
    try {
      await axios.delete(`${API}/tasks/${taskId}`, {
        headers: getAuthHeader()
      });
      setTasks(tasks.filter(task => task.id !== taskId));
    } catch (error) {
      console.error('Failed to delete task:', error);
    }
  };

  const getColorClass = (color) => {
    const colorOption = COLOR_OPTIONS.find(c => c.value === color);
    return colorOption ? colorOption.color : 'bg-blue-500';
  };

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
          <div className="flex items-center justify-between mb-4">
            <div>
              <h1 className="text-2xl font-bold text-gray-800">FocusLog</h1>
              <p className="text-sm text-gray-600">مرحباً، {user?.username}</p>
            </div>
            <button
              onClick={logout}
              className="px-4 py-2 text-sm text-gray-600 hover:text-gray-800"
            >
              تسجيل الخروج
            </button>
          </div>
          
          {/* Navigation */}
          <div className="flex gap-2 overflow-x-auto">
            <button
              onClick={() => window.location.href = '/'}
              className="px-4 py-2 bg-blue-100 text-blue-700 rounded-lg font-medium text-sm whitespace-nowrap"
            >
              المهام اليومية
            </button>
            <button
              onClick={() => window.location.href = '/completed'}
              className="px-4 py-2 text-gray-600 hover:bg-gray-100 rounded-lg font-medium text-sm whitespace-nowrap"
            >
              سجل الإنجاز
            </button>
            <button
              onClick={() => window.location.href = '/analytics'}
              className="px-4 py-2 text-gray-600 hover:bg-gray-100 rounded-lg font-medium text-sm whitespace-nowrap"
            >
              التحليلات
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-4xl mx-auto px-4 py-8">
        <div className="mb-6">
          <h2 className="text-xl font-semibold text-gray-800 mb-2">
            مهام اليوم
          </h2>
          <p className="text-gray-600 text-sm">
            {tasks.length === 0 ? 'لا توجد مهام اليوم' : `${tasks.length} مهمة`}
          </p>
        </div>

        {/* Tasks List */}
        <div className="space-y-3 mb-6">
          {tasks.map((task) => (
            <div
              key={task.id}
              className="bg-white rounded-xl shadow-sm hover:shadow-md transition-shadow p-4 flex items-center gap-3 group"
            >
              {/* Color Indicator */}
              <div className={`w-1 h-12 rounded-full ${getColorClass(task.color_tag)}`}></div>

              {/* Task Content */}
              <div 
                className="flex-1 cursor-pointer"
                onClick={() => setSelectedTask(task)}
              >
                <p className="text-gray-800 font-medium">{task.title}</p>
              </div>

              {/* Actions */}
              <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    setSelectedTask(task);
                  }}
                  className="p-2 text-blue-600 hover:bg-blue-50 rounded-lg transition-colors"
                  title="مؤقت التركيز"
                >
                  <Clock size={20} />
                </button>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    handleCompleteTask(task.id);
                  }}
                  className="p-2 text-green-600 hover:bg-green-50 rounded-lg transition-colors"
                  title="إنجاز المهمة"
                >
                  <CheckCircle2 size={20} />
                </button>
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    handleDeleteTask(task.id);
                  }}
                  className="p-2 text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                  title="حذف المهمة"
                >
                  <Trash2 size={20} />
                </button>
              </div>
            </div>
          ))}
        </div>

        {/* Add Task Form */}
        {showAddForm ? (
          <div className="bg-white rounded-xl shadow-lg p-6">
            <form onSubmit={handleAddTask}>
              <div className="mb-4">
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  عنوان المهمة
                </label>
                <input
                  type="text"
                  value={newTaskTitle}
                  onChange={(e) => setNewTaskTitle(e.target.value)}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent outline-none"
                  placeholder="أدخل المهمة..."
                  autoFocus
                  dir="auto"
                />
              </div>

              <div className="mb-4">
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  التصنيف
                </label>
                <div className="flex gap-2 flex-wrap">
                  {COLOR_OPTIONS.map((color) => (
                    <button
                      key={color.value}
                      type="button"
                      onClick={() => setSelectedColor(color.value)}
                      className={`px-4 py-2 rounded-lg text-sm font-medium text-white transition-all ${
                        color.color
                      } ${color.hover} ${
                        selectedColor === color.value
                          ? 'ring-2 ring-offset-2 ring-gray-400 scale-105'
                          : ''
                      }`}
                    >
                      {color.label}
                    </button>
                  ))}
                </div>
              </div>

              <div className="flex gap-2">
                <button
                  type="submit"
                  className="flex-1 bg-blue-600 text-white py-2 px-4 rounded-lg font-medium hover:bg-blue-700 transition-colors"
                >
                  إضافة المهمة
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setShowAddForm(false);
                    setNewTaskTitle('');
                  }}
                  className="px-4 py-2 text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
                >
                  إلغاء
                </button>
              </div>
            </form>
          </div>
        ) : (
          <button
            onClick={() => setShowAddForm(true)}
            className="w-full bg-blue-600 text-white py-4 rounded-xl font-medium hover:bg-blue-700 transition-colors flex items-center justify-center gap-2 shadow-lg hover:shadow-xl"
          >
            <Plus size={24} />
            <span>إضافة مهمة جديدة</span>
          </button>
        )}
      </main>

      {/* Pomodoro Timer Modal */}
      {selectedTask && (
        <PomodoroTimer
          task={selectedTask}
          onClose={() => setSelectedTask(null)}
        />
      )}
    </div>
  );
};

export default HomePage;
