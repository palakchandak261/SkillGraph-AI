import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/Layout';
import { StudentProvider } from './context/StudentContext';

import Home from './pages/Home';
import MarketDashboard from './pages/MarketDashboard';
import CareerIntelligence from './pages/CareerIntelligence';
import SkillsProfile from './pages/SkillsProfile';
import SkillGapAnalyzer from './pages/SkillGapAnalyzer';
import LearningRoadmap from './pages/LearningRoadmap';
import OpportunityMatcher from './pages/OpportunityMatcher';
import CareerSimulator from './pages/CareerSimulator';
import TransferableSkills from './pages/TransferableSkills';
import ProjectGenerator from './pages/ProjectGenerator';
import EmergingSkillRadar from './pages/EmergingSkillRadar';
import CareerTransitionGraph from './pages/CareerTransitionGraph';
import SkillGapPriorityScore from './pages/SkillGapPriorityScore';
import CareerAlternatives from './pages/CareerAlternatives';
import CareerGraphPage from './pages/CareerGraphPage';
import StudentProgress from './pages/StudentProgress';
import IndiaMarketPage from './pages/IndiaMarketPage';
import IndiaJobsPage from './pages/IndiaJobsPage';

function App() {
  return (
    <StudentProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route path="/" element={<Home />} />
            <Route path="/dashboard" element={<MarketDashboard />} />
            <Route path="/careers" element={<CareerIntelligence />} />
            <Route path="/careers/:careerId" element={<CareerIntelligence />} />
            <Route path="/profile" element={<SkillsProfile />} />
            <Route path="/gap-analysis" element={<SkillGapAnalyzer />} />
            <Route path="/roadmap" element={<LearningRoadmap />} />
            <Route path="/opportunities" element={<OpportunityMatcher />} />
            <Route path="/simulator" element={<CareerSimulator />} />
            <Route path="/transferable" element={<TransferableSkills />} />
            <Route path="/projects" element={<ProjectGenerator />} />
            <Route path="/future-radar" element={<EmergingSkillRadar />} />
            <Route path="/career-transitions" element={<CareerTransitionGraph />} />
            <Route path="/skill-priority" element={<SkillGapPriorityScore />} />
            <Route path="/alternatives" element={<CareerAlternatives />} />
            <Route path="/graph" element={<CareerGraphPage />} />
            <Route path="/progress" element={<StudentProgress />} />
            <Route path="/india" element={<IndiaMarketPage />} />
            <Route path="/india/jobs" element={<IndiaJobsPage />} />
            <Route path="/system/*" element={<Navigate to="/" replace />} />
            <Route path="/data" element={<Navigate to="/careers" replace />} />
            <Route path="/skills" element={<Navigate to="/profile" replace />} />
            <Route path="/pipeline" element={<Navigate to="/" replace />} />
            <Route path="/gap-analyzer" element={<Navigate to="/gap-analysis" replace />} />
            <Route path="/forecast" element={<Navigate to="/dashboard" replace />} />
            <Route path="/evaluation" element={<Navigate to="/" replace />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </StudentProvider>
  );
}

export default App;
