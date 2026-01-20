import { useEffect, useState } from "react";
import { fetchLatestIncident } from "../api/incidents";

export default function useIncident() {
  const [incident, setIncident] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchLatestIncident()
      .then(setIncident)
      .finally(() => setLoading(false));
  }, []);

  return { incident, loading };
}
