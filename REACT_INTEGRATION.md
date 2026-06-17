# React Dashboard Integration Guide

## Overview
This guide helps integrate the Face Attendance API with a React dashboard frontend.

## API Base URL Configuration

```javascript
// config/api.js
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

export const api = {
  dashboard: {
    statistics: `${API_BASE_URL}/dashboard/statistics`,
    analytics: `${API_BASE_URL}/dashboard/analytics`,
  },
  employees: {
    list: `${API_BASE_URL}/employees`,
    get: (id) => `${API_BASE_URL}/employees/${id}`,
    profile: (id, days = 30) => `${API_BASE_URL}/employees/profile/${id}?days=${days}`,
    create: `${API_BASE_URL}/employees`,
    update: (id) => `${API_BASE_URL}/employees/${id}`,
    delete: (id) => `${API_BASE_URL}/employees/${id}`,
  },
  attendance: {
    history: `${API_BASE_URL}/attendance-history`,
    dailySummary: (date) => `${API_BASE_URL}/attendance-history/daily-summary/${date}`,
    employeeHistory: (empId) => `${API_BASE_URL}/attendance-history/employee/${empId}`,
    manualEntry: `${API_BASE_URL}/attendance-history/manual-entry`,
    recent: `${API_BASE_URL}/attendance/recent`,
  },
  unknownFaces: {
    list: `${API_BASE_URL}/unknown-faces`,
    get: (id) => `${API_BASE_URL}/unknown-faces/${id}`,
    update: (id) => `${API_BASE_URL}/unknown-faces/${id}`,
    assign: (id) => `${API_BASE_URL}/unknown-faces/${id}/assign-employee`,
    delete: (id) => `${API_BASE_URL}/unknown-faces/${id}`,
    upload: `${API_BASE_URL}/unknown-faces/upload`,
    summary: `${API_BASE_URL}/unknown-faces/stats/summary`,
  },
  reports: {
    daily: (date, format = 'json') => `${API_BASE_URL}/reports/daily/${date}?format=${format}`,
    range: (startDate, endDate, format = 'json', empId = null) => 
      `${API_BASE_URL}/reports/range?start_date=${startDate}&end_date=${endDate}&format=${format}${empId ? `&employee_id=${empId}` : ''}`,
    monthly: (year, month, format = 'json') => `${API_BASE_URL}/reports/monthly/${year}/${month}?format=${format}`,
  },
  settings: {
    all: `${API_BASE_URL}/settings`,
    get: (key) => `${API_BASE_URL}/settings/${key}`,
    update: (key) => `${API_BASE_URL}/settings/${key}`,
    delete: (key) => `${API_BASE_URL}/settings/${key}`,
    initialize: `${API_BASE_URL}/settings/initialize-defaults`,
    auditLogs: `${API_BASE_URL}/settings/audit-logs`,
  },
};
```

## Hooks for Data Fetching

### useDashboardStats
```javascript
// hooks/useDashboardStats.js
import { useState, useEffect } from 'react';
import { api } from '../config/api';

export const useDashboardStats = () => {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const response = await fetch(api.dashboard.statistics);
        if (!response.ok) throw new Error('Failed to fetch statistics');
        const data = await response.json();
        setStats(data.data);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    fetchStats();
    const interval = setInterval(fetchStats, 5 * 60 * 1000); // Refresh every 5 min
    return () => clearInterval(interval);
  }, []);

  return { stats, loading, error };
};
```

### useAttendanceHistory
```javascript
// hooks/useAttendanceHistory.js
import { useState, useEffect } from 'react';
import { api } from '../config/api';

export const useAttendanceHistory = (employeeId, startDate, endDate, status) => {
  const [records, setRecords] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetchHistory = async (skip = 0, limit = 50) => {
    setLoading(true);
    try {
      let url = api.attendance.history + '?';
      const params = new URLSearchParams();
      
      if (employeeId) params.append('employee_id', employeeId);
      if (startDate) params.append('start_date', startDate);
      if (endDate) params.append('end_date', endDate);
      if (status) params.append('status', status);
      params.append('limit', limit);
      params.append('skip', skip);

      const response = await fetch(url + params.toString());
      if (!response.ok) throw new Error('Failed to fetch history');
      
      const data = await response.json();
      setRecords(data.data.records);
      setTotal(data.data.total);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, [employeeId, startDate, endDate, status]);

  return { records, total, loading, error, fetchHistory };
};
```

### useEmployeeProfile
```javascript
// hooks/useEmployeeProfile.js
import { useState, useEffect } from 'react';
import { api } from '../config/api';

export const useEmployeeProfile = (employeeId, days = 30) => {
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchProfile = async () => {
      try {
        const response = await fetch(api.employees.profile(employeeId, days));
        if (!response.ok) throw new Error('Employee not found');
        const data = await response.json();
        setProfile(data.data);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    if (employeeId) fetchProfile();
  }, [employeeId, days]);

  return { profile, loading, error };
};
```

## Component Examples

### Dashboard Component
```javascript
// components/Dashboard.js
import React from 'react';
import { useDashboardStats } from '../hooks/useDashboardStats';

export const Dashboard = () => {
  const { stats, loading, error } = useDashboardStats();

  if (loading) return <div>Loading...</div>;
  if (error) return <div>Error: {error}</div>;
  if (!stats) return <div>No data</div>;

  return (
    <div className="dashboard">
      <h1>Attendance Dashboard</h1>
      
      <div className="summary">
        <div className="card">
          <h3>Total Employees</h3>
          <p className="value">{stats.summary.total_employees}</p>
        </div>
        <div className="card">
          <h3>Present Today</h3>
          <p className="value">{stats.today.present}</p>
        </div>
        <div className="card">
          <h3>Absent Today</h3>
          <p className="value">{stats.today.absent}</p>
        </div>
        <div className="card">
          <h3>Late Today</h3>
          <p className="value">{stats.today.late}</p>
        </div>
      </div>

      <div className="stats">
        <div className="stat-group">
          <h3>Attendance: {stats.today.attendance_percentage}%</h3>
          <div className="progress-bar">
            <div 
              className="progress" 
              style={{width: `${stats.today.attendance_percentage}%`}}
            ></div>
          </div>
        </div>

        <div className="stat-group">
          <h3>Weekly: {stats.weekly.present} Present, {stats.weekly.absent} Absent</h3>
          <div className="stat-list">
            {stats.recent_activity.map((activity, idx) => (
              <div key={idx} className="activity-item">
                <span>{activity.employee_name}</span>
                <span>{activity.status}</span>
                <span>{new Date(activity.timestamp).toLocaleTimeString()}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
```

### Attendance History Component
```javascript
// components/AttendanceHistory.js
import React, { useState } from 'react';
import { useAttendanceHistory } from '../hooks/useAttendanceHistory';

export const AttendanceHistory = () => {
  const [filters, setFilters] = useState({
    employeeId: '',
    startDate: '',
    endDate: '',
    status: '',
  });
  const [page, setPage] = useState(0);

  const { records, total, loading, fetchHistory } = useAttendanceHistory(
    filters.employeeId || null,
    filters.startDate || null,
    filters.endDate || null,
    filters.status || null
  );

  const handleFilterChange = (e) => {
    const { name, value } = e.target;
    setFilters(prev => ({ ...prev, [name]: value }));
    setPage(0);
  };

  const handleNextPage = () => {
    setPage(page + 1);
    fetchHistory(page * 50 + 50, 50);
  };

  const handlePrevPage = () => {
    if (page > 0) {
      setPage(page - 1);
      fetchHistory((page - 1) * 50, 50);
    }
  };

  return (
    <div className="attendance-history">
      <h2>Attendance History</h2>
      
      <div className="filters">
        <input
          type="text"
          name="employeeId"
          placeholder="Employee ID"
          value={filters.employeeId}
          onChange={handleFilterChange}
        />
        <input
          type="date"
          name="startDate"
          value={filters.startDate}
          onChange={handleFilterChange}
        />
        <input
          type="date"
          name="endDate"
          value={filters.endDate}
          onChange={handleFilterChange}
        />
        <select name="status" value={filters.status} onChange={handleFilterChange}>
          <option value="">All Status</option>
          <option value="check-in">Check-in</option>
          <option value="check-out">Check-out</option>
        </select>
      </div>

      <table className="records-table">
        <thead>
          <tr>
            <th>Employee ID</th>
            <th>Name</th>
            <th>Timestamp</th>
            <th>Status</th>
            <th>Confidence</th>
          </tr>
        </thead>
        <tbody>
          {loading ? (
            <tr><td colSpan="5">Loading...</td></tr>
          ) : (
            records.map(record => (
              <tr key={record._id}>
                <td>{record.employee_id}</td>
                <td>{record.employee_name}</td>
                <td>{new Date(record.timestamp).toLocaleString()}</td>
                <td>{record.status}</td>
                <td>{record.confidence?.toFixed(2)}</td>
              </tr>
            ))
          )}
        </tbody>
      </table>

      <div className="pagination">
        <button onClick={handlePrevPage} disabled={page === 0}>Previous</button>
        <span>Page {page + 1} of {Math.ceil(total / 50)}</span>
        <button onClick={handleNextPage} disabled={(page + 1) * 50 >= total}>Next</button>
      </div>
    </div>
  );
};
```

### Employee Profile Component
```javascript
// components/EmployeeProfile.js
import React from 'react';
import { useEmployeeProfile } from '../hooks/useEmployeeProfile';

export const EmployeeProfile = ({ employeeId }) => {
  const { profile, loading, error } = useEmployeeProfile(employeeId);

  if (loading) return <div>Loading...</div>;
  if (error) return <div>Error: {error}</div>;
  if (!profile) return <div>No profile found</div>;

  const { profile: emp, attendance_summary, today } = profile;

  return (
    <div className="employee-profile">
      <div className="profile-header">
        <h2>{emp.name}</h2>
        <p>{emp.role} - {emp.department}</p>
      </div>

      <div className="profile-details">
        <div className="detail-group">
          <label>Email:</label>
          <p>{emp.email}</p>
        </div>
        <div className="detail-group">
          <label>Phone:</label>
          <p>{emp.phone}</p>
        </div>
        <div className="detail-group">
          <label>Status:</label>
          <p>{emp.employment_status}</p>
        </div>
        <div className="detail-group">
          <label>Shift:</label>
          <p>{emp.shift_start} - {emp.shift_end}</p>
        </div>
      </div>

      <div className="attendance-summary">
        <h3>Attendance Summary (30 days)</h3>
        <div className="summary-stats">
          <div className="stat">
            <label>Days Present:</label>
            <p>{attendance_summary.days_present}/{attendance_summary.period_days}</p>
          </div>
          <div className="stat">
            <label>Attendance %:</label>
            <p>{attendance_summary.attendance_percentage}%</p>
          </div>
          <div className="stat">
            <label>Check-ins:</label>
            <p>{attendance_summary.check_ins}</p>
          </div>
        </div>

        <div className="today-status">
          <h4>Today's Status: {today.status}</h4>
          {today.check_in_time && <p>Check-in: {today.check_in_time}</p>}
          {today.check_out_time && <p>Check-out: {today.check_out_time}</p>}
        </div>
      </div>
    </div>
  );
};
```

### Reports Export Component
```javascript
// components/ReportsExport.js
import React, { useState } from 'react';
import { api } from '../config/api';

export const ReportsExport = () => {
  const [reportType, setReportType] = useState('daily');
  const [format, setFormat] = useState('json');
  const [date, setDate] = useState(new Date().toISOString().split('T')[0]);
  const [loading, setLoading] = useState(false);

  const handleExport = async () => {
    setLoading(true);
    try {
      let url;
      if (reportType === 'daily') {
        url = api.reports.daily(date, format);
      } else if (reportType === 'monthly') {
        const year = new Date(date).getFullYear();
        const month = new Date(date).getMonth() + 1;
        url = api.reports.monthly(year, month, format);
      }

      const response = await fetch(url);
      
      if (format === 'json') {
        const data = await response.json();
        console.log(data);
        // Display data or show confirmation
      } else {
        // Download file
        const blob = await response.blob();
        const filename = `report_${date}.${format === 'excel' ? 'xlsx' : 'pdf'}`;
        const link = document.createElement('a');
        link.href = window.URL.createObjectURL(blob);
        link.download = filename;
        link.click();
      }
    } catch (err) {
      console.error('Export failed:', err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="reports-export">
      <h2>Export Reports</h2>
      
      <div className="export-form">
        <div className="form-group">
          <label>Report Type:</label>
          <select value={reportType} onChange={(e) => setReportType(e.target.value)}>
            <option value="daily">Daily</option>
            <option value="monthly">Monthly</option>
          </select>
        </div>

        <div className="form-group">
          <label>Date:</label>
          <input 
            type="date" 
            value={date} 
            onChange={(e) => setDate(e.target.value)}
          />
        </div>

        <div className="form-group">
          <label>Format:</label>
          <select value={format} onChange={(e) => setFormat(e.target.value)}>
            <option value="json">JSON</option>
            <option value="excel">Excel</option>
            <option value="pdf">PDF</option>
          </select>
        </div>

        <button onClick={handleExport} disabled={loading}>
          {loading ? 'Exporting...' : 'Export Report'}
        </button>
      </div>
    </div>
  );
};
```

## Error Handling Helper

```javascript
// utils/errorHandler.js
export const handleApiError = (error) => {
  if (error instanceof TypeError) {
    return 'Network error. Please check your connection.';
  }
  
  if (error.response?.status === 404) {
    return 'Resource not found';
  }
  
  if (error.response?.status === 400) {
    return 'Invalid request data';
  }
  
  if (error.response?.status === 500) {
    return 'Server error. Please try again later.';
  }
  
  return error.message || 'An error occurred';
};
```

## Environment Variables

Create `.env` file:
```
REACT_APP_API_URL=http://localhost:8000
REACT_APP_API_TIMEOUT=30000
```

## Component Structure Example

```
src/
├── components/
│   ├── Dashboard.js
│   ├── AttendanceHistory.js
│   ├── EmployeeProfile.js
│   ├── EmployeeDirectory.js
│   ├── UnknownFaces.js
│   ├── ReportsExport.js
│   ├── Settings.js
│   └── Layout.js
├── hooks/
│   ├── useDashboardStats.js
│   ├── useAttendanceHistory.js
│   ├── useEmployeeProfile.js
│   ├── useEmployees.js
│   └── useUnknownFaces.js
├── config/
│   └── api.js
├── utils/
│   ├── errorHandler.js
│   └── formatters.js
├── pages/
│   ├── DashboardPage.js
│   ├── AttendancePage.js
│   ├── EmployeesPage.js
│   ├── ReportsPage.js
│   └── SettingsPage.js
└── App.js
```

## Key Features for Dashboard

1. **Real-time Dashboard** - Auto-refresh statistics every 5 minutes
2. **Attendance Management** - View, filter, and export attendance
3. **Employee Profiles** - Detailed employee information and stats
4. **Reports** - Generate and export daily, range, and monthly reports
5. **Analytics** - View trends, top attendees, and frequent absentees
6. **Unknown Faces** - Review and manage unknown face detections
7. **Settings** - Configure system parameters

## API Integration Best Practices

1. **Use Hooks** - Create custom hooks for each data type
2. **Error Handling** - Always handle errors gracefully
3. **Loading States** - Show loading indicators during fetch
4. **Caching** - Consider caching frequently accessed data
5. **Pagination** - Use pagination for large datasets
6. **Filtering** - Implement advanced filters
7. **Export** - Support multiple export formats

---

For more details, see `API_DOCUMENTATION.md` and `QUICKSTART.md`
