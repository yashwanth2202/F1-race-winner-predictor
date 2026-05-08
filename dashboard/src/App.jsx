import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Trophy, CloudRain, Thermometer, MapPin, Flag, ChevronRight, Activity } from 'lucide-react';

function App() {
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [schedule, setSchedule] = useState([]);
  const [selectedRound, setSelectedRound] = useState(null);

  useEffect(() => {
    fetchScheduleAndInitialData();
  }, []);

  const fetchScheduleAndInitialData = async () => {
    setLoading(true);
    try {
      // Fetch schedule first
      const schedRes = await fetch('http://localhost:8000/api/schedule');
      const schedData = await schedRes.json();
      if (schedData.error) throw new Error(schedData.error);
      setSchedule(schedData);
      
      // Then fetch initial prediction (latest round)
      await fetchPrediction();
    } catch (err) {
      setError(err.message);
      setLoading(false);
    }
  };

  const fetchPrediction = async (round = null) => {
    setLoading(true);
    try {
      const url = round ? `http://localhost:8000/api/predict?round=${round}` : 'http://localhost:8000/api/predict';
      const response = await fetch(url);
      const result = await response.json();
      if (result.error) throw new Error(result.error);
      setData(result);
      if (!selectedRound) setSelectedRound(result.race.round);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleTrackChange = (e) => {
    const round = parseInt(e.target.value);
    setSelectedRound(round);
    fetchPrediction(round);
  };

  if (loading && !data) {
    return (
      <div className="loading-container">
        <motion.div 
          animate={{ skew: [-10, -10], scale: [1, 1.05, 1] }}
          className="logo"
        >
          F1<span>PREDICTOR</span>
        </motion.div>
        <div className="loader-bar">
          <div className="loader-progress"></div>
        </div>
        <p style={{ color: 'var(--f1-silver)', marginTop: '1rem', fontSize: '0.8rem', letterSpacing: '1px' }}>
          FETCHING LIVE TELEMETRY...
        </p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="loading-container">
        <h2 style={{ fontStyle: 'italic' }}>CONNECTION ERROR</h2>
        <p>{error}</p>
        <button onClick={() => fetchPrediction(selectedRound)} className="f1-card" style={{ marginTop: '1rem', cursor: 'pointer', padding: '1rem' }}>
          RETRY
        </button>
      </div>
    );
  }

  const winner = data.predictions[0];
  const top10 = data.predictions.slice(0, 10);

  return (
    <div className="dashboard-container">
      <header>
        <div className="logo">
          F1<span>PREDICTOR</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
          {schedule.length > 0 && (
            <select 
              value={selectedRound || ''} 
              onChange={handleTrackChange}
              className="track-selector"
              disabled={loading}
            >
              {schedule.map(track => (
                <option key={track.round} value={track.round}>
                  RD {track.round}: {track.name}
                </option>
              ))}
            </select>
          )}
          <div style={{ background: 'var(--f1-red)', padding: '4px 12px', fontSize: '0.7rem', fontWeight: 900, fontStyle: 'italic' }}>
            {loading ? 'SIMULATING...' : 'LIVE FORM'}
          </div>
          <Activity size={20} color="var(--f1-red)" />
        </div>
      </header>

      <main style={{ opacity: loading ? 0.5 : 1, transition: 'opacity 0.3s' }}>
        <motion.div 
          initial={{ opacity: 0, x: -50 }}
          animate={{ opacity: 1, x: 0 }}
          className="f1-card hero-winner"
        >
          <div className="winner-info">
            <h2>Predicted Winner</h2>
            <div className="winner-name">{winner.driverId.replace('_', ' ')}</div>
            <div style={{ display: 'flex', gap: '2rem', color: 'var(--f1-silver)', fontWeight: 700, textTransform: 'uppercase', fontSize: '0.9rem' }}>
              <span>Expected Finish: <span style={{ color: 'white' }}>{winner.expected_pos}</span></span>
              <span>Grid Form: <span style={{ color: 'var(--f1-red)' }}>P{winner.grid}</span></span>
            </div>
          </div>
          <div style={{ display: 'flex', justifyContent: 'flex-end', opacity: 0.1 }}>
            <Trophy size={180} color="white" />
          </div>
        </motion.div>

        <div className="prediction-grid">
          <motion.div 
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
            className="f1-card"
            style={{ padding: '0' }}
          >
            <div style={{ padding: '1.5rem', borderBottom: '1px solid var(--f1-grey)' }}>
              <h3 style={{ fontSize: '1.2rem', textTransform: 'uppercase', fontStyle: 'italic', fontWeight: 900 }}>
                Race Prediction Rankings
              </h3>
            </div>
            <div className="rankings-table">
              <div className="table-header">
                <div>Pos</div>
                <div>Driver</div>
                <div>Grid Form</div>
                <div>Exp. Pos</div>
              </div>
              {top10.map((driver, idx) => (
                <motion.div 
                  key={driver.driverId}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: 0.3 + idx * 0.05 }}
                  className="ranking-row"
                >
                  <div className={`rank-num ${idx === 0 ? 'top-1' : ''}`}>{driver.rank}</div>
                  <div className="driver-name">{driver.driverId.replace('_', ' ')}</div>
                  <div style={{ color: 'var(--f1-silver)', fontWeight: 600 }}>P{driver.grid}</div>
                  <div style={{ fontWeight: 900, color: idx === 0 ? 'var(--f1-red)' : 'white' }}>{driver.expected_pos}</div>
                </motion.div>
              ))}
            </div>
          </motion.div>

          <div className="stats-panel">
            <motion.div 
              initial={{ opacity: 0, x: 50 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: 0.4 }}
              className="f1-card"
            >
              <h3 style={{ marginBottom: '1.5rem', fontSize: '0.9rem', display: 'flex', alignItems: 'center', gap: '0.5rem', textTransform: 'uppercase', fontWeight: 900, color: 'var(--f1-red)' }}>
                <Flag size={18} /> Event Info
              </h3>
              <div className="stat-item">
                <div className="stat-label">Grand Prix</div>
                <div className="stat-value" style={{ fontSize: '1.4rem' }}>{data.race.circuit}</div>
              </div>
              <div className="stat-item">
                <div className="stat-label">Location</div>
                <div className="stat-value" style={{ fontSize: '1rem', color: 'var(--f1-silver)' }}>{data.race.location}</div>
              </div>
              <div className="stat-item">
                <div className="stat-label">Season / Round</div>
                <div className="stat-value" style={{ fontSize: '1.2rem' }}>{data.race.year} • RD {data.race.round}</div>
              </div>
            </motion.div>

            <motion.div 
              initial={{ opacity: 0, x: 50 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: 0.5 }}
              className="f1-card"
            >
              <h3 style={{ marginBottom: '1.5rem', fontSize: '0.9rem', display: 'flex', alignItems: 'center', gap: '0.5rem', textTransform: 'uppercase', fontWeight: 900, color: 'var(--f1-red)' }}>
                <CloudRain size={18} /> Simulated Weather
              </h3>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
                <div className="stat-item">
                  <div className="stat-label">Air Temp</div>
                  <div className="stat-value">{data.weather.temp}°C</div>
                </div>
                <div className="stat-item">
                  <div className="stat-label">Rain</div>
                  <div className="stat-value">{data.weather.rain}mm</div>
                </div>
              </div>
            </motion.div>
          </div>
        </div>
      </main>

      <footer>
        <p>Formula 1 Race Winner Predictor • Data via FastF1 & Open-Meteo</p>
        <p style={{ marginTop: '0.5rem', fontWeight: 700, color: 'white' }}>
          © Yashwanth Gandham
        </p>
      </footer>
    </div>
  );
}

export default App;
