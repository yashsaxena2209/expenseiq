import { Link } from 'react-router';

import EmptyState from '../components/EmptyState.jsx';
import PageHeader from '../components/PageHeader.jsx';
import { useAuth } from '../hooks/useAuth.jsx';

export default function DashboardPage() {
  const { user } = useAuth();
  const name = user?.first_name;
  return (
    <div className="space-y-8">
      <PageHeader
        title={name ? `Welcome, ${name}` : 'Welcome'}
        description="Your monthly spending summary and charts will appear here."
      />
      <EmptyState title="Your dashboard is on its way">
        Spending summaries, category breakdowns and budgets arrive on Day 3. For now, start by{' '}
        <Link to="/expenses" className="font-semibold text-emerald-300 hover:text-emerald-200">
          adding your expenses
        </Link>
        .
      </EmptyState>
    </div>
  );
}
