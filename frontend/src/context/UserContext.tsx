import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { User, UserProfileSummary } from '../types';
import { api } from '../services/api';

interface UserContextType {
  users: User[];
  currentUser: User | null;
  profileSummary: UserProfileSummary | null;
  loading: boolean;
  setCurrentUserId: (userId: string) => void;
  refreshUserProfile: () => Promise<void>;
  resetAllDemoData: () => Promise<void>;
}

const UserContext = createContext<UserContextType | undefined>(undefined);

export const UserProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [users, setUsers] = useState<User[]>([]);
  const [currentUserId, setCurrentUserIdState] = useState<string>('avinash');
  const [profileSummary, setProfileSummary] = useState<UserProfileSummary | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  // Load users on mount
  useEffect(() => {
    const loadUsers = async () => {
      try {
        const uList = await api.getUsers();
        setUsers(uList);
        if (uList.length > 0 && !uList.find(u => u.user_id === currentUserId)) {
          const defaultUser = uList.find(u => u.user_id === 'avinash');
          setCurrentUserIdState(defaultUser ? defaultUser.user_id : uList[0].user_id);
        }
      } catch (err) {
        console.error('Failed to load users:', err);
      } finally {
        setLoading(false);
      }
    };
    loadUsers();
  }, []);

  // Load active user's profile summary when currentUserId changes
  const refreshUserProfile = useCallback(async () => {
    if (!currentUserId) return;
    try {
      const data = await api.getUserProfile(currentUserId);
      setProfileSummary(data.profile_summary);
    } catch (err) {
      console.error('Failed to load profile summary:', err);
    }
  }, [currentUserId]);

  useEffect(() => {
    refreshUserProfile();
  }, [refreshUserProfile]);

  const setCurrentUserId = (userId: string) => {
    setCurrentUserIdState(userId);
  };

  const resetAllDemoData = async () => {
    try {
      await api.resetDemoData();
      const uList = await api.getUsers();
      setUsers(uList);
      await refreshUserProfile();
    } catch (err) {
      console.error('Failed to reset demo data:', err);
    }
  };

  const currentUser = users.find(u => u.user_id === currentUserId) || null;

  return (
    <UserContext.Provider
      value={{
        users,
        currentUser,
        profileSummary,
        loading,
        setCurrentUserId,
        refreshUserProfile,
        resetAllDemoData
      }}
    >
      {children}
    </UserContext.Provider>
  );
};

export const useUser = () => {
  const context = useContext(UserContext);
  if (!context) {
    throw new Error('useUser must be used within a UserProvider');
  }
  return context;
};

