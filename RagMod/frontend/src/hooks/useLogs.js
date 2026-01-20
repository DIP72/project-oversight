import { useState, useEffect, useRef, useCallback } from 'react';
import { fetchLiveLogs, fetchServices } from '../api/logs';

/**
 * Custom hook for managing live log polling
 * 
 * @param {Object} options - Hook options
 * @param {string} options.service - Filter by service name
 * @param {number} options.minutes - Time range (default: 5)
 * @param {number} options.limit - Max entries (default: 100)
 * @param {string} options.search - Text search filter
 * @param {number} options.interval - Polling interval in ms (default: 5000)
 * @param {boolean} options.autoStart - Start polling automatically (default: true)
 */
export default function useLogs({
  service = null,
  minutes = 5,
  limit = 100,
  search = null,
  interval = 5000,
  autoStart = true
} = {}) {
  const [logs, setLogs] = useState([]);
  const [services, setServices] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [isPolling, setIsPolling] = useState(autoStart);
  const [lastUpdated, setLastUpdated] = useState(null);

  const intervalRef = useRef(null);
  const isMountedRef = useRef(true);

  // Fetch logs function
  const fetchLogsData = useCallback(async () => {
    if (!isMountedRef.current) return;

    try {
      setLoading(true);
      setError(null);

      const data = await fetchLiveLogs({ service, minutes, limit, search });

      if (isMountedRef.current) {
        setLogs(data.entries || []);
        setLastUpdated(new Date());
      }
    } catch (err) {
      if (isMountedRef.current) {
        setError(err.message);
        console.error('Failed to fetch logs:', err);
      }
    } finally {
      if (isMountedRef.current) {
        setLoading(false);
      }
    }
  }, [service, minutes, limit, search]);

  // Fetch available services
  const fetchServicesData = useCallback(async () => {
    try {
      const data = await fetchServices();
      if (isMountedRef.current) {
        setServices(data.services || []);
      }
    } catch (err) {
      console.error('Failed to fetch services:', err);
    }
  }, []);

  // Start polling
  const startPolling = useCallback(() => {
    setIsPolling(true);
  }, []);

  // Stop polling
  const stopPolling = useCallback(() => {
    setIsPolling(false);
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
  }, []);

  // Toggle polling
  const togglePolling = useCallback(() => {
    if (isPolling) {
      stopPolling();
    } else {
      startPolling();
    }
  }, [isPolling, startPolling, stopPolling]);

  // Manual refresh
  const refresh = useCallback(() => {
    fetchLogsData();
  }, [fetchLogsData]);

  // Effect: Setup polling interval
  useEffect(() => {
    if (isPolling) {
      // Fetch immediately
      fetchLogsData();

      // Then set up interval
      intervalRef.current = setInterval(fetchLogsData, interval);
    } else if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }

    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
    };
  }, [isPolling, interval, fetchLogsData]);

  // Effect: Fetch services on mount
  useEffect(() => {
    fetchServicesData();
  }, [fetchServicesData]);

  // Effect: Cleanup on unmount
  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
    };
  }, []);

  return {
    logs,
    services,
    loading,
    error,
    isPolling,
    lastUpdated,
    startPolling,
    stopPolling,
    togglePolling,
    refresh
  };
}
