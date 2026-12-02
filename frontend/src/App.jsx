import { Navigate, Route, Routes } from 'react-router-dom'
import Landing from './pages/Landing'
import Results from './pages/Results'
import Stylist from './pages/Stylist'
import Activity from './owner/Activity'
import AuthPage from './owner/AuthPage'
import OwnerLayout from './owner/Layout'
import Overview from './owner/Overview'
import Products from './owner/Products'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/stylist" element={<Stylist />} />
      <Route path="/results/:id" element={<Results />} />
      <Route path="/owner/login" element={<AuthPage mode="login" />} />
      <Route path="/owner/register" element={<AuthPage mode="register" />} />
      <Route path="/owner" element={<OwnerLayout />}>
        <Route index element={<Overview />} />
        <Route path="products" element={<Products />} />
        <Route path="activity" element={<Activity />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
