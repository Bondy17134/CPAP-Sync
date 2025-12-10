import { supabase } from './supabaseClient'
import { useEffect, useState } from "react"

import './App.css';

function App() {
  const [items, setItems] = useState([])
  const [filteredItems, setFilteredItems] = useState([])
  const [errorMsg, setErrorMsg] = useState("")
  const [loading, setLoading] = useState(true)
  const [statusFilter, setStatusFilter] = useState("ALL")
  const [searchTerm, setSearchTerm] = useState("")

  useEffect(() => {
    loadData()
  }, [])

  useEffect(() => {
    filterItems()
  }, [items, statusFilter, searchTerm])

  async function loadData() {
    setLoading(true)
    setErrorMsg("")

    try {
      const { data, error } = await supabase
        .from("sync_items")
        .select("*")
        .order("updated_at", { ascending: false })

      if (error) {
        setErrorMsg(`Error: ${error.message}`)
      } else {
        setItems(data || [])
      }
    } catch (err) {
      setErrorMsg(`Error: ${err.message}`)
    } finally {
      setLoading(false)
    }
  }

  function filterItems() {
    let filtered = items

    // Filter by status
    if (statusFilter !== "ALL") {
      filtered = filtered.filter(item => item.status === statusFilter)
    }

    // Filter by search term
    if (searchTerm) {
      filtered = filtered.filter(item =>
        item.external_id?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        item.job_type?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        item.source?.toLowerCase().includes(searchTerm.toLowerCase())
      )
    }

    setFilteredItems(filtered)
  }

  function getStatusBadge(status) {
    const styles = {
      SUCCESS: { backgroundColor: '#10b981', color: 'white' },
      FAIL: { backgroundColor: '#ef4444', color: 'white' },
      PENDING: { backgroundColor: '#f59e0b', color: 'white' }
    }
    return (
      <span className="status-badge" style={styles[status] || {}}>
        {status}
      </span>
    )
  }

  function formatDate(dateString) {
    if (!dateString) return '-'
    const date = new Date(dateString)
    return date.toLocaleString()
  }

  const stats = {
    total: items.length,
    success: items.filter(i => i.status === 'SUCCESS').length,
    fail: items.filter(i => i.status === 'FAIL').length,
    pending: items.filter(i => i.status === 'PENDING').length
  }

  return (
    <div className="app-container">
      <header className="header">
        <h1>Sync Tracking Dashboard</h1>
        <button onClick={loadData} className="refresh-btn" disabled={loading}>
          {loading ? 'Loading...' : 'Refresh'}
        </button>
      </header>

      {errorMsg && (
        <div className="error-banner">
          {errorMsg}
        </div>
      )}

      <div className="stats-container">
        <div className="stat-card">
          <div className="stat-label">Total</div>
          <div className="stat-value">{stats.total}</div>
        </div>
        <div className="stat-card success">
          <div className="stat-label">Success</div>
          <div className="stat-value">{stats.success}</div>
        </div>
        <div className="stat-card fail">
          <div className="stat-label">Failed</div>
          <div className="stat-value">{stats.fail}</div>
        </div>
        <div className="stat-card pending">
          <div className="stat-label">Pending</div>
          <div className="stat-value">{stats.pending}</div>
        </div>
      </div>

      <div className="filters-container">
        <input
          type="text"
          placeholder="Search by ID, job type, or source..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          className="search-input"
        />
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="status-filter"
        >
          <option value="ALL">All Statuses</option>
          <option value="SUCCESS">Success</option>
          <option value="FAIL">Failed</option>
          <option value="PENDING">Pending</option>
        </select>
      </div>

      {loading ? (
        <div className="loading">Loading...</div>
      ) : filteredItems.length === 0 ? (
        <div className="empty-state">
          {searchTerm || statusFilter !== "ALL"
            ? "No items match your filters."
            : "No sync items found."}
        </div>
      ) : (
        <div className="table-container">
          <table className="items-table">
            <thead>
              <tr>
                <th>Status</th>
                <th>Job Type</th>
                <th>Source</th>
                <th>External ID</th>
                <th>Target Ref</th>
                <th>Retry Count</th>
                <th>Updated At</th>
                <th>Error</th>
              </tr>
            </thead>
            <tbody>
              {filteredItems.map(row => (
                <tr key={row.id}>
                  <td>{getStatusBadge(row.status)}</td>
                  <td className="job-type">{row.job_type}</td>
                  <td>{row.source}</td>
                  <td className="external-id">{row.external_id}</td>
                  <td className="target-ref">{row.target_ref || '-'}</td>
                  <td className="retry-count">{row.retry_count || 0}</td>
                  <td className="date">{formatDate(row.updated_at)}</td>
                  <td className="error-msg" title={row.error_message}>
                    {row.error_message ? (
                      <span className="error-text">{row.error_message.substring(0, 50)}{row.error_message.length > 50 ? '...' : ''}</span>
                    ) : '-'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <div className="footer">
        Showing {filteredItems.length} of {items.length} items
      </div>
    </div>
  );
}

export default App;
