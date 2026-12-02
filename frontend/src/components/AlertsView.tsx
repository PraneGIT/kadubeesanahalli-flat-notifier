import { useCallback, useEffect, useState, type FormEvent } from 'react';
import {
  createAlert,
  deleteAlert,
  fetchAlerts,
  fetchDeliveryLog,
  updateAlert,
} from '../api';
import type { AlertRuleIn, AlertRuleOut, DeliveryLogOut } from '../types';
import {
  formatFurnishingLabel,
  formatINR,
  formatRelativeDate,
  formatSourceLabel,
} from '../utils/format';

const LOCALITY_OPTIONS = [
  'Kadubeesanahalli',
  'Bellandur',
  'Panathur',
  'Marathahalli',
  'Munnekollal',
  'Brookefield',
  'Doddanekkundi',
  'Varthur',
  'HSR Layout',
  'Sarjapur Road',
  'Whitefield',
];

const BHK_OPTIONS = ['1BHK', '2BHK', '3BHK', 'Shared'] as const;

const FURNISHING_OPTIONS = [
  'fully_furnished',
  'semi_furnished',
  'unfurnished',
] as const;

const SOURCE_OPTIONS = ['facebook', 'twitter', 'reddit', 'telegram', 'manual'] as const;

type BrowserPerm = NotificationPermission | 'unsupported';

function getBrowserPermission(): BrowserPerm {
  if (typeof Notification === 'undefined') {
    return 'unsupported';
  }
  return Notification.permission;
}

function toSlug(val: string): string {
  return val.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
}

interface RuleFormState {
  name: string;
  localities: string[];
  bhk: string[];
  maxRent: string;
  maxDeposit: string;
  minNoBrokerScore: string;
  digestMode: 'instant' | 'daily';
  furnishing: string[];
  sources: string[];
  webhookUrl: string;
  bachelorFriendlyOnly: boolean;
  active: boolean;
}

const EMPTY_FORM: RuleFormState = {
  name: '',
  localities: ['Kadubeesanahalli'],
  bhk: ['2BHK'],
  maxRent: '35000',
  maxDeposit: '',
  minNoBrokerScore: '70',
  digestMode: 'instant',
  furnishing: [],
  sources: [],
  webhookUrl: '',
  bachelorFriendlyOnly: false,
  active: true,
};

function ruleToForm(rule: AlertRuleOut): RuleFormState {
  return {
    name: rule.name,
    localities: [...rule.localities],
    bhk: [...rule.bhk],
    maxRent: rule.maxRentINR !== null ? String(rule.maxRentINR) : '',
    maxDeposit: rule.maxDepositINR !== null ? String(rule.maxDepositINR) : '',
    minNoBrokerScore: String(rule.minNoBrokerScore),
    digestMode: rule.digestEnabled ? 'daily' : 'instant',
    furnishing: [...rule.furnishing],
    sources: [...rule.sources],
    webhookUrl: rule.webhookUrl ?? '',
    bachelorFriendlyOnly: rule.bachelorFriendlyOnly,
    active: rule.active,
  };
}

function toggleArrayItem(list: string[], value: string): string[] {
  return list.includes(value)
    ? list.filter((item) => item !== value)
    : [...list, value];
}

export function AlertsView() {
  const [rules, setRules] = useState<AlertRuleOut[]>([]);
  const [deliveryLog, setDeliveryLog] = useState<DeliveryLogOut[]>([]);
  const [loading, setLoading] = useState(true);
  const [logLoading, setLogLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [browserPerm, setBrowserPerm] = useState<BrowserPerm>(getBrowserPermission);
  const [testToast, setTestToast] = useState<string | null>(null);

  const [isFormOpen, setIsFormOpen] = useState(true);
  const [editingRuleId, setEditingRuleId] = useState<number | null>(null);
  const [form, setForm] = useState<RuleFormState>(EMPTY_FORM);
  const [saving, setSaving] = useState(false);
  const [busyRuleId, setBusyRuleId] = useState<number | null>(null);

  const loadRules = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchAlerts();
      setRules(data);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to load alert rules.');
    } finally {
      setLoading(false);
    }
  }, []);

  const loadLog = useCallback(async () => {
    setLogLoading(true);
    try {
      const logs = await fetchDeliveryLog(50);
      setDeliveryLog(logs);
    } catch {
      // keep existing log if refresh fails
    } finally {
      setLogLoading(false);
    }
  }, []);

  useEffect(() => {
    void Promise.all([loadRules(), loadLog()]);
  }, [loadRules, loadLog]);

  const handleRequestBrowserNotif = async () => {
    if (typeof Notification === 'undefined') {
      setBrowserPerm('unsupported');
      return;
    }
    try {
      const perm = await Notification.requestPermission();
      setBrowserPerm(perm);
    } catch {
      setBrowserPerm(getBrowserPermission());
    }
  };

  const handleSendTestNotification = () => {
    if (typeof Notification !== 'undefined' && Notification.permission === 'granted') {
      try {
        new Notification('NestPulse Bangalore — Test Alert', {
          body: '2BHK Direct Owner in Kadubeesanahalli · ₹32,000/mo · Score 92/100',
        });
        setTestToast(
          'Browser notification dispatched! You will receive desktop alerts when new matching flats arrive.',
        );
        return;
      } catch {
        // fall through to in-app confirmation
      }
    }
    setTestToast(
      'In-app test alert verified: 2BHK Direct Owner in Kadubeesanahalli (₹32,000/mo, Score 92). Enable browser permission above for OS desktop popups.',
    );
  };

  const openCreateForm = () => {
    setEditingRuleId(null);
    setForm(EMPTY_FORM);
    setIsFormOpen(true);
    setError(null);
  };

  const openEditForm = (rule: AlertRuleOut) => {
    setEditingRuleId(rule.id);
    setForm(ruleToForm(rule));
    setIsFormOpen(true);
    setError(null);
  };

  const handleFormSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!form.name.trim()) {
      setError('Alert rule name is required.');
      return;
    }

    const parsedRent = form.maxRent.trim() ? Number(form.maxRent) : null;
    const parsedDeposit = form.maxDeposit.trim() ? Number(form.maxDeposit) : null;
    const parsedScore = Number(form.minNoBrokerScore);

    const payload: AlertRuleIn = {
      name: form.name.trim(),
      localities: form.localities,
      bhk: form.bhk,
      maxRentINR:
        parsedRent !== null && Number.isFinite(parsedRent) && parsedRent >= 0
          ? parsedRent
          : null,
      maxDepositINR:
        parsedDeposit !== null && Number.isFinite(parsedDeposit) && parsedDeposit >= 0
          ? parsedDeposit
          : null,
      minNoBrokerScore:
        Number.isFinite(parsedScore) && parsedScore >= 0 && parsedScore <= 100
          ? parsedScore
          : 70,
      bachelorFriendlyOnly: form.bachelorFriendlyOnly,
      furnishing: form.furnishing,
      sources: form.sources,
      webhookUrl: form.webhookUrl.trim() || null,
      digestEnabled: form.digestMode === 'daily',
      active: form.active,
    };

    setSaving(true);
    setError(null);
    try {
      if (editingRuleId !== null) {
        const updated = await updateAlert(editingRuleId, payload);
        setRules((prev) =>
          prev.map((r) => (r.id === editingRuleId ? updated : r)),
        );
      } else {
        const created = await createAlert(payload);
        setRules((prev) => [created, ...prev]);
      }
      setForm(EMPTY_FORM);
      setEditingRuleId(null);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to save alert rule.');
    } finally {
      setSaving(false);
    }
  };

  const handleToggleActive = async (rule: AlertRuleOut) => {
    setBusyRuleId(rule.id);
    setError(null);
    try {
      const updated = await updateAlert(rule.id, { active: !rule.active });
      setRules((prev) => prev.map((r) => (r.id === rule.id ? updated : r)));
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to toggle rule.');
    } finally {
      setBusyRuleId(null);
    }
  };

  const handleDeleteRule = async (ruleId: number) => {
    setBusyRuleId(ruleId);
    setError(null);
    try {
      await deleteAlert(ruleId);
      setRules((prev) => prev.filter((r) => r.id !== ruleId));
      if (editingRuleId === ruleId) {
        setIsFormOpen(false);
        setEditingRuleId(null);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to delete rule.');
    } finally {
      setBusyRuleId(null);
    }
  };

  return (
    <div className="alerts-view">
      {error && <div className="error-banner">{error}</div>}

      {/* Browser Notification Opt-in Panel */}
      <section className="section-panel" aria-labelledby="browser-notif-heading">
        <div className="section-panel-header">
          <div>
            <h2 id="browser-notif-heading" className="section-heading">
              Browser Desktop Notifications
            </h2>
            <p className="section-desc">
              Get instant desktop alerts when a new direct-owner flat matches your
              rules after a sync or manual import.
            </p>
          </div>
          <span
            id="browser-notification-status"
            className={`perm-badge perm-${browserPerm}`}
          >
            Status: {browserPerm}
          </span>
        </div>

        <div className="browser-notif-actions">
          <button
            id="enable-browser-notifications-btn"
            type="button"
            className="btn btn-primary"
            disabled={browserPerm === 'unsupported' || browserPerm === 'granted'}
            onClick={() => void handleRequestBrowserNotif()}
          >
            {browserPerm === 'granted'
              ? 'Browser Notifications Enabled'
              : browserPerm === 'denied'
                ? 'Permission Blocked in Browser'
                : browserPerm === 'unsupported'
                  ? 'Browser Notifications Unsupported'
                  : 'Enable Browser Notifications'}
          </button>

          <button
            id="send-test-notification-btn"
            type="button"
            className="btn"
            onClick={handleSendTestNotification}
          >
            Send Test Notification
          </button>
        </div>

        {testToast && (
          <div id="alerts-test-toast" className="sync-feedback-banner" role="status">
            <span>{testToast}</span>
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => setTestToast(null)}
            >
              Dismiss
            </button>
          </div>
        )}
      </section>

      {/* Alert Rules CRUD */}
      <section className="section-panel" aria-labelledby="alert-rules-heading">
        <div className="section-panel-header">
          <div>
            <h2 id="alert-rules-heading" className="section-heading">
              Alert Rules ({rules.length})
            </h2>
            <p className="section-desc">
              Every newly synced or imported post is evaluated against your active
              rules.
            </p>
          </div>
          <button
            id="new-alert-rule-btn"
            type="button"
            className="btn btn-primary"
            onClick={openCreateForm}
          >
            + New Alert Rule
          </button>
        </div>

        {isFormOpen && (
          <form
            id="alert-rule-form"
            className="alert-form"
            onSubmit={(e) => void handleFormSubmit(e)}
          >
            <div className="alert-form-header">
              <h3 className="alert-form-title">
                {editingRuleId !== null ? 'Edit Alert Rule' : 'Create Alert Rule'}
              </h3>
            </div>

            <div className="form-row-2">
              <div className="filter-field">
                <label className="filter-label" htmlFor="alert-form-name">
                  Rule Name
                </label>
                <input
                  id="alert-form-name"
                  type="text"
                  className="input-control"
                  placeholder="e.g. Kadubeesanahalli 2BHK — No Broker"
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  required
                />
              </div>

              <div className="filter-field">
                <label className="filter-label" htmlFor="alert-form-digest">
                  Delivery Cadence
                </label>
                <select
                  id="alert-form-digest"
                  className="select-control"
                  value={form.digestMode}
                  onChange={(e) =>
                    setForm({
                      ...form,
                      digestMode: e.target.value as 'instant' | 'daily',
                    })
                  }
                >
                  <option value="instant">Instant (real-time)</option>
                  <option value="daily">Daily Digest</option>
                </select>
              </div>
            </div>

            <div className="form-row-3">
              <div className="filter-field">
                <label className="filter-label" htmlFor="alert-form-max-rent">
                  Max Rent (₹/mo)
                </label>
                <input
                  id="alert-form-max-rent"
                  type="number"
                  min="0"
                  step="500"
                  className="input-control mono-num"
                  placeholder="Any"
                  value={form.maxRent}
                  onChange={(e) => setForm({ ...form, maxRent: e.target.value })}
                />
              </div>

              <div className="filter-field">
                <label className="filter-label" htmlFor="alert-form-max-deposit">
                  Max Deposit (₹)
                </label>
                <input
                  id="alert-form-max-deposit"
                  type="number"
                  min="0"
                  step="5000"
                  className="input-control mono-num"
                  placeholder="Any"
                  value={form.maxDeposit}
                  onChange={(e) => setForm({ ...form, maxDeposit: e.target.value })}
                />
              </div>

              <div className="filter-field">
                <label className="filter-label" htmlFor="alert-form-min-score">
                  Min No-Broker Score (0–100)
                </label>
                <input
                  id="alert-form-min-score"
                  type="number"
                  min="0"
                  max="100"
                  className="input-control mono-num"
                  value={form.minNoBrokerScore}
                  onChange={(e) =>
                    setForm({ ...form, minNoBrokerScore: e.target.value })
                  }
                />
              </div>
            </div>

            <div className="filter-field">
              <span className="filter-label">Localities (empty = any)</span>
              <div className="checkbox-grid">
                {LOCALITY_OPTIONS.map((loc) => (
                  <label key={loc} className="checkbox-label">
                    <input
                      id={`alert-form-locality-${toSlug(loc)}`}
                      type="checkbox"
                      checked={form.localities.includes(loc)}
                      onChange={() =>
                        setForm({
                          ...form,
                          localities: toggleArrayItem(form.localities, loc),
                        })
                      }
                    />
                    <span>{loc}</span>
                  </label>
                ))}
              </div>
            </div>

            <div className="form-row-2">
              <div className="filter-field">
                <span className="filter-label">BHK (empty = any)</span>
                <div className="checkbox-grid">
                  {BHK_OPTIONS.map((bhk) => (
                    <label key={bhk} className="checkbox-label">
                      <input
                        id={`alert-form-bhk-${bhk}`}
                        type="checkbox"
                        checked={form.bhk.includes(bhk)}
                        onChange={() =>
                          setForm({
                            ...form,
                            bhk: toggleArrayItem(form.bhk, bhk),
                          })
                        }
                      />
                      <span>{bhk}</span>
                    </label>
                  ))}
                </div>
              </div>

              <div className="filter-field">
                <span className="filter-label">Sources (empty = all)</span>
                <div className="checkbox-grid">
                  {SOURCE_OPTIONS.map((src) => (
                    <label key={src} className="checkbox-label">
                      <input
                        id={`alert-form-source-${src}`}
                        type="checkbox"
                        checked={form.sources.includes(src)}
                        onChange={() =>
                          setForm({
                            ...form,
                            sources: toggleArrayItem(form.sources, src),
                          })
                        }
                      />
                      <span>{formatSourceLabel(src)}</span>
                    </label>
                  ))}
                </div>
              </div>
            </div>

            <div className="filter-field">
              <span className="filter-label">Furnishing (empty = any)</span>
              <div className="checkbox-grid">
                {FURNISHING_OPTIONS.map((furn) => (
                  <label key={furn} className="checkbox-label">
                    <input
                      id={`alert-form-furnishing-${furn}`}
                      type="checkbox"
                      checked={form.furnishing.includes(furn)}
                      onChange={() =>
                        setForm({
                          ...form,
                          furnishing: toggleArrayItem(form.furnishing, furn),
                        })
                      }
                    />
                    <span>{formatFurnishingLabel(furn)}</span>
                  </label>
                ))}
              </div>
            </div>

            <div className="filter-field">
              <label className="filter-label" htmlFor="alert-form-webhook-url">
                Optional Webhook URL (Slack / Discord / n8n)
              </label>
              <input
                id="alert-form-webhook-url"
                type="url"
                className="input-control"
                placeholder="https://hooks.slack.com/services/..."
                value={form.webhookUrl}
                onChange={(e) => setForm({ ...form, webhookUrl: e.target.value })}
              />
            </div>

            <div className="toggle-group">
              <label className="checkbox-label">
                <input
                  id="alert-form-bachelor-only"
                  type="checkbox"
                  checked={form.bachelorFriendlyOnly}
                  onChange={(e) =>
                    setForm({ ...form, bachelorFriendlyOnly: e.target.checked })
                  }
                />
                <span>Bachelor / Friends friendly only</span>
              </label>

              <label className="checkbox-label">
                <input
                  id="alert-form-active"
                  type="checkbox"
                  checked={form.active}
                  onChange={(e) => setForm({ ...form, active: e.target.checked })}
                />
                <span>Rule active</span>
              </label>
            </div>

            <div className="alert-form-actions">
              <button
                id="alert-form-submit-btn"
                type="submit"
                className="btn btn-primary"
                disabled={saving}
              >
                {saving
                  ? 'Saving…'
                  : editingRuleId !== null
                    ? 'Save Changes'
                    : 'Create Rule'}
              </button>
              <button
                id="alert-form-cancel-btn"
                type="button"
                className="btn"
                onClick={() => {
                  setIsFormOpen(false);
                  setEditingRuleId(null);
                }}
              >
                Cancel
              </button>
            </div>
          </form>
        )}

        {loading ? (
          <p className="card-snippet">Loading alert rules…</p>
        ) : rules.length === 0 ? (
          <div className="empty-state">
            <h2>No alert rules configured</h2>
            <p>Create a rule to get notified on matching Kadubeesanahalli flats.</p>
          </div>
        ) : (
          <div className="rules-list">
            {rules.map((rule) => (
              <article
                key={rule.id}
                id={`alert-rule-card-${rule.id}`}
                className={`rule-card ${rule.active ? '' : 'is-paused'}`}
              >
                <div className="rule-card-top">
                  <header className="rule-title-group">
                    <h3 className="rule-name">{rule.name}</h3>
                    <span
                      className={`verdict-pill ${
                        rule.active ? 'verdict-direct_owner' : 'verdict-uncertain'
                      }`}
                    >
                      {rule.active ? 'Active' : 'Paused'}
                    </span>
                    <span className="crosspost-pill">
                      {rule.digestEnabled ? 'Daily Digest' : 'Instant'}
                    </span>
                  </header>

                  <div className="rule-card-actions">
                    <button
                      id={`alert-toggle-btn-${rule.id}`}
                      type="button"
                      className="btn btn-sm"
                      disabled={busyRuleId === rule.id}
                      onClick={() => void handleToggleActive(rule)}
                    >
                      {rule.active ? 'Pause' : 'Resume'}
                    </button>
                    <button
                      id={`alert-edit-btn-${rule.id}`}
                      type="button"
                      className="btn btn-sm"
                      disabled={busyRuleId === rule.id}
                      onClick={() => openEditForm(rule)}
                    >
                      Edit
                    </button>
                    <button
                      id={`alert-delete-btn-${rule.id}`}
                      type="button"
                      className="btn btn-sm btn-danger-soft"
                      disabled={busyRuleId === rule.id}
                      onClick={() => void handleDeleteRule(rule.id)}
                    >
                      Delete
                    </button>
                  </div>
                </div>

                <div className="rule-meta-grid">
                  <span>
                    <strong>Localities:</strong>{' '}
                    {rule.localities.length > 0 ? rule.localities.join(', ') : 'Any'}
                  </span>
                  <span>
                    <strong>BHK:</strong>{' '}
                    {rule.bhk.length > 0 ? rule.bhk.join(', ') : 'Any'}
                  </span>
                  <span>
                    <strong>Max Rent:</strong>{' '}
                    <span className="mono-num">
                      {rule.maxRentINR !== null ? formatINR(rule.maxRentINR) : 'Any'}
                    </span>
                  </span>
                  <span>
                    <strong>Min Score:</strong>{' '}
                    <span className="mono-num">{rule.minNoBrokerScore}/100</span>
                  </span>
                  {rule.maxDepositINR !== null && (
                    <span>
                      <strong>Max Deposit:</strong>{' '}
                      <span className="mono-num">
                        {formatINR(rule.maxDepositINR)}
                      </span>
                    </span>
                  )}
                  {rule.bachelorFriendlyOnly && (
                    <span>
                      <strong>Preference:</strong> Bachelor / Friends friendly
                    </span>
                  )}
                  {rule.webhookUrl && (
                    <span>
                      <strong>Webhook:</strong> {rule.webhookUrl}
                    </span>
                  )}
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      {/* Delivery Log */}
      <section className="section-panel" aria-labelledby="delivery-log-heading">
        <div className="section-panel-header">
          <div>
            <h2 id="delivery-log-heading" className="section-heading">
              Notification Delivery Log
            </h2>
            <p className="section-desc">
              Audit trail of in-app alerts, webhook dispatches, and digest queues.
            </p>
          </div>
          <button
            id="refresh-delivery-log-btn"
            type="button"
            className="btn btn-sm"
            disabled={logLoading}
            onClick={() => void loadLog()}
          >
            {logLoading ? 'Refreshing…' : 'Refresh Log'}
          </button>
        </div>

        {deliveryLog.length === 0 ? (
          <p className="card-snippet">
            No delivery events recorded yet. Sync sources or import a matching flat to
            trigger rule notifications.
          </p>
        ) : (
          <div className="table-scroll-wrap">
            <table id="delivery-log-table" className="data-table">
              <thead>
                <tr>
                  <th>Time</th>
                  <th>Channel</th>
                  <th>Status</th>
                  <th>Target</th>
                  <th>Detail</th>
                </tr>
              </thead>
              <tbody>
                {deliveryLog.map((entry) => (
                  <tr key={entry.id}>
                    <td className="mono-num">{formatRelativeDate(entry.createdAt)}</td>
                    <td>{entry.channel}</td>
                    <td>
                      <span
                        className={`verdict-pill ${
                          entry.status === 'delivered'
                            ? 'verdict-direct_owner'
                            : entry.status === 'queued'
                              ? 'verdict-uncertain'
                              : 'verdict-likely_broker'
                        }`}
                      >
                        {entry.status}
                      </span>
                    </td>
                    <td>{entry.target ?? '—'}</td>
                    <td>{entry.detail ?? '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
