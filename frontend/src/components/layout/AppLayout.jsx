import Sidebar from './Sidebar';
import TopBar from './TopBar';
import Footer from './Footer';

export default function AppLayout({ children }) {
  return (
    <div className="bg-background text-on-surface font-body-md min-h-screen" style={{
      backgroundImage: `url("data:image/svg+xml,%3Csvg width='40' height='40' xmlns='http://www.w3.org/2000/svg'%3E%3Ccircle cx='20' cy='20' r='1' fill='%23ffffff' fill-opacity='0.06'/%3E%3C/svg%3E")`,
      backgroundRepeat: 'repeat',
      backgroundSize: '40px 40px'
    }}>
      <Sidebar />
      <main className="ml-0 md:ml-64 min-h-screen">
        <TopBar />
        <div className="p-8 max-w-7xl mx-auto space-y-stack-md">
          {children}
        </div>
        <Footer />
      </main>
    </div>
  );
}
