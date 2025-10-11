import React, { useState, useEffect, useRef } from 'react';
import { Play, Pause, X, Clock } from 'lucide-react';
import axios from 'axios';
import { useAuth } from '../contexts/AuthContext';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const PomodoroTimer = ({ task, onClose }) => {
  const [seconds, setSeconds] = useState(0);
  const [isRunning, setIsRunning] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const { getAuthHeader } = useAuth();
  const intervalRef = useRef(null);

  useEffect(() => {
    if (isRunning) {
      intervalRef.current = setInterval(() => {
        setSeconds((prev) => prev + 1);
      }, 1000);
    } else {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
      }
    }

    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
      }
    };
  }, [isRunning]);

  const startSession = async () => {
    try {
      const response = await axios.post(
        `${API}/focus/start`,
        {
          task_id: task.id,
          session_type: 'pomodoro'
        },
        { headers: getAuthHeader() }
      );
      setSessionId(response.data.id);
      setIsRunning(true);
    } catch (error) {
      console.error('Failed to start session:', error);
    }
  };

  const stopSession = async () => {
    if (sessionId) {
      try {
        await axios.patch(
          `${API}/focus/${sessionId}/stop`,
          {},
          { headers: getAuthHeader() }
        );
      } catch (error) {
        console.error('Failed to stop session:', error);
      }
    }
    setIsRunning(false);
  };

  const formatTime = (totalSeconds) => {
    const hours = Math.floor(totalSeconds / 3600);
    const minutes = Math.floor((totalSeconds % 3600) / 60);
    const secs = totalSeconds % 60;

    if (hours > 0) {
      return `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
    }
    return `${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  const handleClose = () => {
    if (isRunning) {
      stopSession();
    }
    onClose();
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-2xl shadow-2xl p-8 max-w-md w-full">
        <div className="flex items-center justify-between mb-6">
          <h3 className="text-xl font-bold text-gray-800">مؤقت التركيز</h3>
          <button
            onClick={handleClose}
            className="p-2 text-gray-500 hover:text-gray-700 hover:bg-gray-100 rounded-lg transition-colors"
          >
            <X size={20} />
          </button>
        </div>

        <div className="mb-6">
          <p className="text-gray-600 text-sm mb-2">المهمة:</p>
          <p className="text-gray-800 font-medium">{task.title}</p>
        </div>

        <div className="flex flex-col items-center justify-center py-8">
          <div className="relative">
            <div className="w-48 h-48 rounded-full border-8 border-blue-100 flex items-center justify-center">
              <div className="text-center">
                <div className="text-5xl font-bold text-gray-800 mb-2">
                  {formatTime(seconds)}
                </div>
                <div className="text-sm text-gray-500">
                  {isRunning ? 'جارٍ العمل...' : 'جاهز للبدء'}
                </div>
              </div>
            </div>
          </div>
        </div>

        <div className="flex gap-3">
          {!isRunning ? (
            <button
              onClick={startSession}
              className="flex-1 bg-blue-600 text-white py-3 px-6 rounded-xl font-medium hover:bg-blue-700 transition-colors flex items-center justify-center gap-2"
            >
              <Play size={20} />
              <span>ابدأ التركيز</span>
            </button>
          ) : (
            <button
              onClick={stopSession}
              className="flex-1 bg-red-600 text-white py-3 px-6 rounded-xl font-medium hover:bg-red-700 transition-colors flex items-center justify-center gap-2"
            >
              <Pause size={20} />
              <span>إيقاف</span>
            </button>
          )}
        </div>

        <div className="mt-6 p-4 bg-blue-50 rounded-lg">
          <div className="flex items-start gap-2">
            <Clock size={16} className="text-blue-600 mt-0.5" />
            <div className="text-sm text-gray-700">
              <p className="font-medium mb-1">نصيحة بومودورو:</p>
              <p className="text-xs">
                اعمل لمدة 25 دقيقة متواصلة، ثم خذ استراحة 5 دقائق. بعد 4 جلسات، خذ استراحة 15-30 دقيقة.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default PomodoroTimer;
