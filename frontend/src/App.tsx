import React from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { ThemeProvider } from './context/ThemeContext';
import { AuthProvider } from './context/AuthContext';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import StockAnalysis from './pages/StockAnalysis';
import BuySellAdvisor from './pages/BuySellAdvisor';
import StockCompare from './pages/StockCompare';
import MutualFunds from './pages/MutualFunds';
import Calculators from './pages/Calculators';
import MarketIntelligence from './pages/MarketIntelligence';
import Portfolio from './pages/Portfolio';
import RiskManagement from './pages/RiskManagement';
import Reports from './pages/Reports';
import Alerts from './pages/Alerts';
import Auth from './pages/Auth';

export default function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <Layout>
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/stocks" element={<StockAnalysis />} />
              <Route path="/advisor" element={<BuySellAdvisor />} />
              <Route path="/compare" element={<StockCompare />} />
              <Route path="/mutual-funds" element={<MutualFunds />} />
              <Route path="/calculators" element={<Calculators />} />
              <Route path="/intelligence" element={<MarketIntelligence />} />
              <Route path="/portfolio" element={<Portfolio />} />
              <Route path="/risk" element={<RiskManagement />} />
              <Route path="/reports" element={<Reports />} />
              <Route path="/alerts" element={<Alerts />} />
              <Route path="/auth" element={<Auth />} />
            </Routes>
          </Layout>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  );
}
