import EmptyState from '../components/EmptyState.jsx';
import PageHeader from '../components/PageHeader.jsx';

/** Placeholder for app sections built in later tasks. */
export default function ComingSoonPage({ title, description, note }) {
  return (
    <div className="space-y-8">
      <PageHeader title={title} description={description} />
      <EmptyState title="Coming soon">{note}</EmptyState>
    </div>
  );
}
