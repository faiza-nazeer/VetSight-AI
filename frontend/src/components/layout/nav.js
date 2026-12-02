import {
  LayoutDashboard, Sprout, ScanSearch, ClipboardList, MessageCircle, Map, CalendarCheck, Store,
  MessageSquareHeart, Inbox, CalendarClock, Users, BookOpen, UserRound, Bell,
} from 'lucide-react';

// key = translation key under "nav."; group = translation key under "navgroup."
export const NAV = {
  farmer: [
    { group: 'ops', items: [
      { to: '/farmer/dashboard', key: 'dashboard', icon: LayoutDashboard },
      { to: '/farmer/farm', key: 'farm', icon: Sprout },
    ] },
    { group: 'diag', items: [
      { to: '/farmer/detect', key: 'detect', icon: ScanSearch },
      { to: '/farmer/records', key: 'records', icon: ClipboardList },
      { to: '/farmer/chatbot', key: 'chatbot', icon: MessageCircle },
      { to: '/farmer/risk-map', key: 'riskMap', icon: Map },
    ] },
    { group: 'services', items: [
      { to: '/farmer/appointments', key: 'appointments', icon: CalendarCheck },
      { to: '/farmer/marketplace', key: 'marketplace', icon: Store },
      { to: '/farmer/feedback', key: 'feedback', icon: MessageSquareHeart },
    ] },
  ],
  vet: [
    { group: 'work', items: [
      { to: '/vet/dashboard', key: 'dashboard', icon: LayoutDashboard },
      { to: '/vet/requests', key: 'requests', icon: Inbox },
      { to: '/vet/availability', key: 'availability', icon: CalendarClock },
    ] },
  ],
  admin: [
    { group: 'manage', items: [
      { to: '/admin/dashboard', key: 'dashboard', icon: LayoutDashboard },
      { to: '/admin/users', key: 'users', icon: Users },
      { to: '/admin/diseases', key: 'diseases', icon: BookOpen },
      { to: '/admin/feedback', key: 'feedbackAdmin', icon: MessageSquareHeart },
    ] },
  ],
};

export const SHARED_NAV = {
  group: 'account',
  items: [
    { to: '/notifications', key: 'notifications', icon: Bell },
    { to: '/profile', key: 'profile', icon: UserRound },
  ],
};
