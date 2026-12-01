import { Toaster } from 'react-hot-toast';

export default function ToastConfig() {
  return (
    <Toaster
      position="top-right"
      toastOptions={{
        duration: 4000,
        style: {
          background: '#1d2024',
          color: '#e1e2e9',
          border: '1px solid rgba(255, 255, 255, 0.12)',
          backdropFilter: 'blur(32px)',
          borderRadius: '12px',
          fontFamily: 'Inter, sans-serif',
          fontSize: '14px',
        },
        success: {
          iconTheme: { primary: '#00F0FF', secondary: '#1d2024' },
        },
        error: {
          iconTheme: { primary: '#ffb4ab', secondary: '#1d2024' },
        },
      }}
    />
  );
}
