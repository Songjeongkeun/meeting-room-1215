import { useState } from 'react';
import ReservationStatusPage from './pages/ReservationStatusPage.jsx';
import ReservationFormPage from './pages/ReservationFormPage.jsx';

function todayString() {
  const now = new Date();
  const mm = String(now.getMonth() + 1).padStart(2, '0');
  const dd = String(now.getDate()).padStart(2, '0');
  return `${now.getFullYear()}-${mm}-${dd}`;
}

export default function App() {
  const [page, setPage] = useState('status'); // 'status' = SCR-001, 'form' = SCR-002
  const [date, setDate] = useState(todayString());

  return (
    <div className="app">
      <header className="service-header">
        <div className="header-inner">
          <button type="button" className="brand" onClick={() => setPage('status')}>
            <span className="logo" aria-hidden="true">
              <span className="logo-mark" />
            </span>
            <span className="brand-name">회의실 예약</span>
          </button>
        </div>
      </header>
      {page === 'status' ? (
        <ReservationStatusPage
          date={date}
          onDateChange={setDate}
          onReserve={() => setPage('form')}
        />
      ) : (
        <ReservationFormPage
          initialDate={date}
          onDone={(savedDate) => {
            setDate(savedDate);
            setPage('status');
          }}
        />
      )}
    </div>
  );
}
