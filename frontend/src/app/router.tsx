import { createBrowserRouter } from 'react-router-dom';
import { AppLayout } from './layout/AppLayout';
import { Dashboard } from '../pages/Dashboard';
import { Ideas } from '../pages/Ideas';
import { VideoReview } from '../pages/VideoReview';
import { Queue } from '../pages/Queue';
import { Profiles } from '../pages/Profiles';
import { ScheduleWorkspace } from '../components/ScheduleWorkspace';
import { Settings } from '../pages/Settings';

export const router = createBrowserRouter([
  {
    path: '/',
    element: <AppLayout />,
    children: [
      {
        index: true,
        element: <Dashboard />,
      },
      {
        path: 'ideas',
        element: <Ideas />,
      },
      {
        path: 'video-review',
        element: <VideoReview />,
      },
      {
        path: 'queue',
        element: <Queue />,
      },
      {path:'schedule',element:<div className="p-6"><h1 className="text-xl font-bold mb-5">Lịch đăng Reels</h1><ScheduleWorkspace /></div>},
      {
        path: 'profiles',
        element: <Profiles />,
      },
      {
        path: 'settings',
        element: <Settings />,
      },
    ],
  },
]);
