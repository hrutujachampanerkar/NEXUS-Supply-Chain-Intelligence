import React, { useEffect, useState } from 'react';
import {
  Activity,
  BarChart3,
  Brain,
  Database,
  Download,
  Globe,
  Info,
  LayoutDashboard,
  Moon,
  Package,
  ShieldAlert,
  Sun,
  TrendingUp,
  Truck,
  Upload,
  Users,
  type LucideIcon,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from 'recharts';
import { apiGet, apiPost, apiUploadCsv, fmtPct, fmtUsd } from './api';

type PageId =
  | 'overview'
  | 'map'
  | 'suppliers'
  | 'procurement'
  | 'inventory'
  | 'shipments'
  | 'risk'
  | 'forecast'
  | 'data'
  | 'pipelines'
  | 'models'
  | 'about';

interface NavItem {
  id: PageId;
  label: string;
  group: string;
  icon: LucideIcon;
  dividerBefore?: boolean;
}

const NAV: NavItem[] = [
  { id: 'overview', label: 'Control Tower', group: 'Command', icon: LayoutDashboard },
  { id: 'map', label: 'Global Network', group: 'Command', icon: Globe },
  { id: 'suppliers', label: 'Suppliers', group: 'Operations', icon: Users, dividerBefore: true },
  { id: 'procurement', label: 'Procurement', group: 'Operations', icon: BarChart3 },
  { id: 'inventory', label: 'Inventory', group: 'Operations', icon: Package },
  { id: 'shipments', label: 'Shipments', group: 'Operations', icon: Truck },
  { id: 'risk', label: 'Risk Engine', group: 'Intelligence', icon: ShieldAlert, dividerBefore: true },
  { id: 'forecast', label: 'Forecasting', group: 'Intelligence', icon: TrendingUp },
  { id: 'models', label: 'ML Models', group: 'Intelligence', icon: Brain },
  { id: 'data', label: 'Data Hub', group: 'Platform', icon: Database, dividerBefore: true },
  { id: 'pipelines', label: 'Pipelines', group: 'Platform', icon: Activity },
  { id: 'about', label: 'About', group: 'Platform', icon: Info },
];

const LIGHT_CHART_PALETTE = ['#263C4A', '#527C80', '#B99B72', '#779CB5', '#729B83', '#C47D78'];
const DARK_CHART_PALETTE = ['#80B4AA', '#91A9BE', '#C7AA82', '#779CB5', '#729B83', '#C47D78'];

const tierPill = (tier: string) => {
  const t = (tier || '').toLowerCase();
  if (t.includes('high performing') || t.includes('optimal') || t.includes('low risk') || t === 'low' || t === 'success')
    return 'pill success';
  if (t.includes('reliable') || t.includes('moderate') || t.includes('medium')) return 'pill info';
  if (t.includes('monitoring') || t.includes('low stock') || t.includes('elevated') || t.includes('excess'))
    return 'pill warning';
  return 'pill critical';
};

export default function App() {
  const [page, setPage] = useState<PageId>('overview');
  const [theme, setTheme] = useState<'light' | 'dark'>('light');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<Record<string, any>>({});

  // Interactive page states
  const [supSearch, setSupSearch] = useState('');
  const [supTier, setSupTier] = useState('All');
  const [invStatus, setInvStatus] = useState('All');
  const [shipRisk, setShipRisk] = useState('All');
  const [shipMode, setShipMode] = useState('All');
  const [uploadRes, setUploadRes] = useState<any>(null);
  const [predRes, setPredRes] = useState<any>(null);
  const [predForm, setPredForm] = useState({
    shipping_mode: 'First Class',
    category_name: 'Cleats',
    market: 'LATAM',
    order_region: 'South America',
    country_iso3: 'BRA',
    customer_segment: 'Consumer',
    days_shipment_scheduled: 1,
    order_item_quantity: 4,
    procurement_spend: 900,
    order_item_discount_rate: 0.05,
    order_month: 11,
    order_quarter: 4,
    order_day_of_week: 2,
    is_weekend_order: 0,
    lpi_overall: 3.2,
    lpi_customs: 2.9,
    lpi_infrastructure: 3.2,
    lpi_timeliness: 3.5,
  });

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
  }, [theme]);

  useEffect(() => {
    if (page === 'about' || page === 'data') return;
    const endpointMap: Partial<Record<PageId, string>> = {
      overview: '/api/overview',
      map: '/api/corridors',
      suppliers: `/api/suppliers?tier=${encodeURIComponent(supTier)}&search=${encodeURIComponent(supSearch)}`,
      procurement: '/api/procurement',
      inventory: `/api/inventory?status=${encodeURIComponent(invStatus)}`,
      shipments: `/api/shipments?risk_tier=${encodeURIComponent(shipRisk)}&shipping_mode=${encodeURIComponent(shipMode)}&limit=60`,
      risk: '/api/corridors',
      forecast: '/api/forecast',
      pipelines: '/api/pipelines',
      models: '/api/models',
    };
    const path = endpointMap[page];
    if (!path) return;
    setLoading(true);
    setError(null);
    apiGet<any>(path)
      .then((res) => setData((prev) => ({ ...prev, [page]: res })))
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [page, supSearch, supTier, invStatus, shipRisk, shipMode]);

  const handlePredict = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await apiPost<any>('/api/predict-delay', predForm);
      setPredRes(res);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setLoading(true);
    setError(null);
    try {
      const res = await apiUploadCsv<any>(file);
      setUploadRes(res);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const activeNav = NAV.find((n) => n.id === page)!;
  const chartPalette = theme === 'dark' ? DARK_CHART_PALETTE : LIGHT_CHART_PALETTE;
  const primaryChart = theme === 'dark' ? '#80B4AA' : '#527C80';
  const secondaryChart = theme === 'dark' ? '#91A9BE' : '#263C4A';
  const champagne = theme === 'dark' ? '#C7AA82' : '#B99B72';
  const tooltipStyle = {
    backgroundColor: theme === 'dark' ? '#20343D' : '#FFFFFF',
    borderColor: theme === 'dark' ? '#2C454E' : '#E2E8E6',
    color: theme === 'dark' ? '#E7EEEC' : '#293B43',
    borderRadius: 6,
    fontSize: 12,
  };

  return (
    <div className="app-shell">
      {/* Persistent Midnight Navy Command Bar */}
      <header className="command-bar">
        <div className="command-bar-inner">
          <div className="brand-mark">
            <div className="brand-logo" aria-hidden="true">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
                <path d="M12 2L21 7V17L12 22L3 17V7L12 2Z" stroke="#C7AA82" strokeWidth="1.8" />
                <path d="M12 7L17 10V14L12 17L7 14V10L12 7Z" fill="#80B4AA" fillOpacity="0.85" />
              </svg>
            </div>
            <div>
              <div className="brand-name">NEXUS</div>
              <div className="brand-tagline">Global Supply Chain &amp; Procurement Intelligence</div>
            </div>
          </div>

          <div className="command-right">
            {data.overview?.data_origin && (
              <span className="nav-badge">Source: {data.overview.data_origin}</span>
            )}
            <button
              className="nav-theme-btn"
              onClick={() => setTheme(theme === 'light' ? 'dark' : 'light')}
            >
              {theme === 'light' ? <Moon size={14} /> : <Sun size={14} />}
              <span>{theme === 'light' ? 'Dark Mode' : 'Light Mode'}</span>
            </button>
          </div>
        </div>
      </header>

      {/* Secondary Horizontal Domain Ribbon */}
      <nav className="nav-ribbon" aria-label="Primary Navigation">
        <div className="nav-ribbon-inner">
          {NAV.map((item) => {
            const Icon = item.icon;
            return (
              <React.Fragment key={item.id}>
                {item.dividerBefore && <span className="tab-divider" />}
                <button
                  className={`tab-btn ${page === item.id ? 'active' : ''}`}
                  onClick={() => setPage(item.id)}
                >
                  <Icon size={15} />
                  <span>{item.label}</span>
                </button>
              </React.Fragment>
            );
          })}
        </div>
      </nav>

      {/* Full-Width Analytical Workspace */}
      <main className="workspace">
        <div className="page-header">
          <div>
            <div className="page-eyebrow">{activeNav.group} Suite</div>
            <h2>{activeNav.label}</h2>
            <p className="page-subtitle">Predict. Monitor. Optimize. Decide — Real-time analytical workspace</p>
          </div>
          <span className="pill champagne">Enterprise v1.0</span>
        </div>

        {error && (
          <div className="error-box">
            Error loading backend data: {error}. Ensure the FastAPI backend is reachable.
          </div>
        )}
        {loading && <div className="loading">Refreshing live metrics from NEXUS API...</div>}

        {/* 1. EXECUTIVE OVERVIEW */}
        {page === 'overview' && data.overview && (
          <>
            <div className="bento-kpi">
              <div className="kpi-hero">
                <div className="kpi-label">Total Procurement Spend</div>
                <div className="kpi-value">{fmtUsd(data.overview.kpis.total_procurement_spend)}</div>
                <div className="kpi-note">Avg order value {fmtUsd(data.overview.kpis.avg_order_value)}</div>
              </div>
              <div className="card" style={{ marginBottom: 0 }}>
                <div className="kpi-label">Total Suppliers</div>
                <div className="kpi-value">{data.overview.kpis.total_suppliers}</div>
                <div className="kpi-note">Derived hubs</div>
              </div>
              <div className="card" style={{ marginBottom: 0 }}>
                <div className="kpi-label">On-Time Delivery</div>
                <div className="kpi-value">{fmtPct(data.overview.kpis.on_time_delivery_pct)}</div>
                <div className="kpi-note">Avg delay {data.overview.kpis.avg_delivery_delay_days}d</div>
              </div>
              <div className="card" style={{ marginBottom: 0 }}>
                <div className="kpi-label">Inventory Value</div>
                <div className="kpi-value">{fmtUsd(data.overview.kpis.total_inventory_value)}</div>
                <div className="kpi-note">{data.overview.kpis.critical_stockout_skus} critical SKUs</div>
              </div>
              <div className="card card-accent" style={{ marginBottom: 0 }}>
                <div className="kpi-label">Est. Savings</div>
                <div className="kpi-value champagne">{fmtUsd(data.overview.kpis.estimated_savings_usd)}</div>
                <div className="kpi-note">Modeled upside</div>
              </div>
              <div className="card card-teal" style={{ marginBottom: 0 }}>
                <div className="kpi-label">Delay Model AUC</div>
                <div className="kpi-value">{data.overview.kpis.best_delay_auc}</div>
                <div className="kpi-note">Chronological test</div>
              </div>
            </div>

            <div className="grid-asymmetric">
              <div className="card">
                <div className="card-title">
                  <span>Monthly Procurement Spend Trend</span>
                  <span className="card-title-sub">2024–2025 Trajectory</span>
                </div>
                <ResponsiveContainer width="100%" height={275}>
                  <AreaChart data={data.overview.monthly_trend}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                    <XAxis dataKey="year_month" tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
                    <YAxis tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
                    <Tooltip contentStyle={tooltipStyle} formatter={(v: any) => fmtUsd(v)} />
                    <Area
                      type="monotone"
                      dataKey="total_spend"
                      stroke={primaryChart}
                      strokeWidth={2}
                      fill={primaryChart}
                      fillOpacity={0.18}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
              <div className="card">
                <div className="card-title">
                  <span>Shipment Delay Distribution</span>
                  <span className="card-title-sub">SLA Buckets</span>
                </div>
                <ResponsiveContainer width="100%" height={275}>
                  <PieChart>
                    <Pie
                      data={data.overview.delay_buckets}
                      dataKey="count"
                      nameKey="delay_bucket"
                      innerRadius={54}
                      outerRadius={88}
                      paddingAngle={2}
                      label
                    >
                      {data.overview.delay_buckets.map((_: any, i: number) => (
                        <Cell key={i} fill={chartPalette[i % chartPalette.length]} />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={tooltipStyle} />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card card-accent">
              <div className="card-title">
                <span>Actionable Procurement &amp; Risk Recommendations</span>
                <span className="card-title-sub">Derived from live analytical engine</span>
              </div>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Priority</th>
                      <th>Recommendation</th>
                      <th>Key Finding</th>
                      <th>Est. Savings</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.overview.recommendations.map((r: any) => (
                      <tr key={r.id}>
                        <td>{r.id}</td>
                        <td>
                          <span className={r.priority === 'HIGH' ? 'pill critical' : 'pill warning'}>
                            {r.priority}
                          </span>
                        </td>
                        <td><strong>{r.title}</strong></td>
                        <td style={{ whiteSpace: 'normal', maxWidth: 460 }}>{r.finding}</td>
                        <td><strong>{fmtUsd(r.estimated_savings_usd)}</strong></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}

        {/* 2. GLOBAL NETWORK MAP */}
        {page === 'map' && data.map && (
          <>
            <div className="notice">{data.map.disclaimer}</div>
            <div className="card card-teal">
              <div className="card-title">
                <span>Global Corridor Risk Exposure</span>
                <span className="card-title-sub">Longitude × Latitude · Bubble = Total Spend</span>
              </div>
              <ResponsiveContainer width="100%" height={340}>
                <ScatterChart margin={{ top: 15, right: 20, bottom: 15, left: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                  <XAxis type="number" dataKey="longitude" name="Longitude" domain={[-130, 165]} tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
                  <YAxis type="number" dataKey="latitude" name="Latitude" domain={[-45, 65]} tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
                  <ZAxis type="number" dataKey="total_spend" range={[80, 900]} name="Spend" />
                  <Tooltip
                    contentStyle={tooltipStyle}
                    formatter={(val: any, name: any) => (name === 'Spend' ? fmtUsd(val) : val)}
                    labelFormatter={(_, payload) => payload?.[0]?.payload?.order_country || ''}
                  />
                  <Scatter data={data.map.corridors} name="Corridors">
                    {data.map.corridors.map((c: any, idx: number) => (
                      <Cell
                        key={idx}
                        fill={
                          c.risk_level === 'Critical'
                            ? '#C47D78'
                            : c.risk_level === 'Elevated'
                            ? '#D2A568'
                            : '#527C80'
                        }
                      />
                    ))}
                  </Scatter>
                </ScatterChart>
              </ResponsiveContainer>
            </div>
            <div className="card">
              <div className="card-title">Country Corridor &amp; World Bank LPI Benchmarks</div>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Country</th>
                      <th>ISO-3</th>
                      <th>Market</th>
                      <th>Shipments</th>
                      <th>Spend</th>
                      <th>Late %</th>
                      <th>LPI Overall</th>
                      <th>Risk</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.map.corridors.map((c: any) => (
                      <tr key={c.country_iso3}>
                        <td><strong>{c.order_country}</strong></td>
                        <td>{c.country_iso3}</td>
                        <td>{c.market}</td>
                        <td>{c.shipment_count}</td>
                        <td>{fmtUsd(c.total_spend)}</td>
                        <td>{fmtPct(c.late_pct)}</td>
                        <td>{c.lpi_overall}</td>
                        <td><span className={tierPill(c.risk_level)}>{c.risk_level}</span></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}

        {/* 3. SUPPLIER INTELLIGENCE */}
        {page === 'suppliers' && data.suppliers && (
          <>
            <div className="grid-kpi">
              <div className="card card-accent" style={{ marginBottom: 0 }}>
                <div className="kpi-label">Avg Score</div>
                <div className="kpi-value champagne">{data.suppliers.summary.avg_performance_score}</div>
                <div className="kpi-note">Scale 0–100</div>
              </div>
              <div className="card" style={{ marginBottom: 0 }}>
                <div className="kpi-label">Reliable</div>
                <div className="kpi-value">{data.suppliers.summary.reliable_count}</div>
              </div>
              <div className="card" style={{ marginBottom: 0 }}>
                <div className="kpi-label">Needs Monitoring</div>
                <div className="kpi-value">{data.suppliers.summary.needs_monitoring_count}</div>
              </div>
              <div className="card card-teal" style={{ marginBottom: 0 }}>
                <div className="kpi-label">Spend HHI</div>
                <div className="kpi-value">{data.suppliers.summary.spend_hhi}</div>
                <div className="kpi-note">{data.suppliers.summary.spend_concentration_label}</div>
              </div>
            </div>
            <div className="card">
              <div className="controls">
                <input
                  placeholder="Search supplier hub..."
                  value={supSearch}
                  onChange={(e) => setSupSearch(e.target.value)}
                />
                <select value={supTier} onChange={(e) => setSupTier(e.target.value)}>
                  <option value="All">All Tiers</option>
                  <option value="High performing">High performing</option>
                  <option value="Reliable">Reliable</option>
                  <option value="Needs monitoring">Needs monitoring</option>
                  <option value="High risk">High risk</option>
                </select>
              </div>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Rank</th>
                      <th>ID</th>
                      <th>Supplier Hub</th>
                      <th>Market</th>
                      <th>Orders</th>
                      <th>Spend</th>
                      <th>On-Time %</th>
                      <th>Avg Delay</th>
                      <th>Score</th>
                      <th>Tier</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.suppliers.suppliers.map((s: any) => (
                      <tr key={s.supplier_node_id}>
                        <td>#{s.rank}</td>
                        <td>{s.supplier_node_id}</td>
                        <td><strong>{s.supplier_node_name}</strong></td>
                        <td>{s.primary_market}</td>
                        <td>{s.order_count}</td>
                        <td>{fmtUsd(s.total_spend)}</td>
                        <td>{fmtPct(s.on_time_delivery_pct)}</td>
                        <td>{s.avg_delay_days}d</td>
                        <td><strong>{s.performance_score}</strong></td>
                        <td><span className={tierPill(s.risk_tier)}>{s.risk_tier}</span></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}

        {/* 4. PROCUREMENT ANALYTICS */}
        {page === 'procurement' && data.procurement && (
          <>
            <div className="grid-kpi">
              <div className="card card-accent" style={{ marginBottom: 0 }}>
                <div className="kpi-label">Total Spend</div>
                <div className="kpi-value">{fmtUsd(data.procurement.summary.total_procurement_spend)}</div>
              </div>
              <div className="card" style={{ marginBottom: 0 }}>
                <div className="kpi-label">Avg Order Value</div>
                <div className="kpi-value">{fmtUsd(data.procurement.summary.average_order_value)}</div>
              </div>
              <div className="card" style={{ marginBottom: 0 }}>
                <div className="kpi-label">Latest MoM Growth</div>
                <div className="kpi-value champagne">{fmtPct(data.procurement.summary.latest_mom_growth_pct)}</div>
              </div>
              <div className="card" style={{ marginBottom: 0 }}>
                <div className="kpi-label">Category HHI</div>
                <div className="kpi-value">{data.procurement.summary.category_hhi}</div>
              </div>
              <div className="card card-teal" style={{ marginBottom: 0 }}>
                <div className="kpi-label">Pareto 80% Nodes</div>
                <div className="kpi-value">{data.procurement.summary.pareto_80pct_supplier_count}</div>
              </div>
            </div>
            <div className="card">
              <div className="card-title">Top Categories by Procurement Spend</div>
              <ResponsiveContainer width="100%" height={295}>
                <BarChart data={data.procurement.categories.slice(0, 12)}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                  <XAxis dataKey="category_name" angle={-20} textAnchor="end" height={60} tick={{ fontSize: 10, fill: 'var(--text-muted)' }} />
                  <YAxis tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
                  <Tooltip contentStyle={tooltipStyle} formatter={(v: any) => fmtUsd(v)} />
                  <Bar dataKey="total_spend" fill={primaryChart} radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="card">
              <div className="card-title">Category Spend Share &amp; Price Variance (CV%)</div>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Category</th>
                      <th>Spend</th>
                      <th>Share %</th>
                      <th>Orders</th>
                      <th>Avg Unit Price</th>
                      <th>Price CV %</th>
                      <th>Late %</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.procurement.categories.map((c: any) => (
                      <tr key={c.category_name}>
                        <td><strong>{c.category_name}</strong></td>
                        <td>{fmtUsd(c.total_spend)}</td>
                        <td>{fmtPct(c.spend_share_pct)}</td>
                        <td>{c.order_count}</td>
                        <td>{fmtUsd(c.avg_unit_price)}</td>
                        <td>{fmtPct(c.price_cv_pct)}</td>
                        <td>{fmtPct(c.late_delivery_pct)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}

        {/* 5. INVENTORY INTELLIGENCE */}
        {page === 'inventory' && data.inventory && (
          <>
            <div className="notice">{data.inventory.summary.provenance_note}</div>
            <div className="grid-kpi">
              <div className="card" style={{ marginBottom: 0 }}>
                <div className="kpi-label">Total SKUs</div>
                <div className="kpi-value">{data.inventory.summary.total_skus}</div>
              </div>
              <div className="card card-accent" style={{ marginBottom: 0 }}>
                <div className="kpi-label">Inventory Value</div>
                <div className="kpi-value">{fmtUsd(data.inventory.summary.total_inventory_value)}</div>
              </div>
              <div className="card" style={{ marginBottom: 0 }}>
                <div className="kpi-label">Avg Turnover</div>
                <div className="kpi-value">{data.inventory.summary.avg_inventory_turnover}×</div>
              </div>
              <div className="card" style={{ marginBottom: 0 }}>
                <div className="kpi-label">Critical Stockout</div>
                <div className="kpi-value" style={{ color: 'var(--status-critical)' }}>
                  {data.inventory.summary.critical_stockout_risk_count}
                </div>
              </div>
              <div className="card" style={{ marginBottom: 0 }}>
                <div className="kpi-label">Excess SKUs</div>
                <div className="kpi-value">{data.inventory.summary.excess_inventory_count}</div>
              </div>
            </div>
            <div className="card">
              <div className="controls">
                <select value={invStatus} onChange={(e) => setInvStatus(e.target.value)}>
                  <option value="All">All Stock Statuses</option>
                  <option value="Critical Stockout Risk">Critical Stockout Risk</option>
                  <option value="Low Stock">Low Stock</option>
                  <option value="Optimal">Optimal</option>
                  <option value="Excess Inventory">Excess Inventory</option>
                </select>
              </div>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Product</th>
                      <th>Category</th>
                      <th>Stock</th>
                      <th>Safety</th>
                      <th>ROP</th>
                      <th>Days Supply</th>
                      <th>Turnover</th>
                      <th>Status</th>
                      <th>Reorder Qty</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.inventory.items.map((i: any) => (
                      <tr key={i.product_card_id}>
                        <td><strong>{i.product_name}</strong></td>
                        <td>{i.category_name}</td>
                        <td>{i.current_stock}</td>
                        <td>{i.safety_stock}</td>
                        <td>{i.reorder_point}</td>
                        <td>{i.days_of_supply}d</td>
                        <td>{i.inventory_turnover_ratio}×</td>
                        <td><span className={tierPill(i.stock_status)}>{i.stock_status}</span></td>
                        <td>{i.recommended_reorder_qty}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}

        {/* 6. SHIPMENT MONITORING */}
        {page === 'shipments' && data.shipments && (
          <>
            <div className="card card-teal">
              <div className="card-title">Shipping Mode SLA Performance</div>
              <ResponsiveContainer width="100%" height={245}>
                <BarChart data={data.shipments.modes}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                  <XAxis dataKey="shipping_mode" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
                  <YAxis tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
                  <Tooltip contentStyle={tooltipStyle} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Bar dataKey="avg_scheduled_days" name="Scheduled Days" fill={primaryChart} radius={[4, 4, 0, 0]} />
                  <Bar dataKey="avg_actual_days" name="Actual Days" fill="#C47D78" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="card">
              <div className="controls">
                <select value={shipRisk} onChange={(e) => setShipRisk(e.target.value)}>
                  <option value="All">All Risk Tiers</option>
                  <option value="High Risk">High Risk</option>
                  <option value="Medium Risk">Medium Risk</option>
                  <option value="Low Risk">Low Risk</option>
                </select>
                <select value={shipMode} onChange={(e) => setShipMode(e.target.value)}>
                  <option value="All">All Modes</option>
                  <option value="First Class">First Class</option>
                  <option value="Second Class">Second Class</option>
                  <option value="Standard Class">Standard Class</option>
                  <option value="Same Day">Same Day</option>
                </select>
              </div>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Order ID</th>
                      <th>Date</th>
                      <th>Country</th>
                      <th>Mode</th>
                      <th>Category</th>
                      <th>Spend</th>
                      <th>Delay Prob</th>
                      <th>Risk Tier</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.shipments.shipments.map((s: any) => (
                      <tr key={s.order_id}>
                        <td>#{s.order_id}</td>
                        <td>{String(s.order_date).slice(0, 10)}</td>
                        <td>{s.order_country}</td>
                        <td>{s.shipping_mode}</td>
                        <td>{s.category_name}</td>
                        <td>{fmtUsd(s.procurement_spend)}</td>
                        <td><strong>{fmtPct(s.predicted_delay_probability * 100)}</strong></td>
                        <td><span className={tierPill(s.predicted_risk_tier)}>{s.predicted_risk_tier}</span></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}

        {/* 7. PREDICTIVE RISK ENGINE (LIVE INFERENCE) */}
        {page === 'risk' && (
          <div className="grid-asymmetric">
            <div className="card card-accent">
              <div className="card-title">
                <span>Live Shipment Delay Risk Inference</span>
                <span className="card-title-sub">Trained ML Pipeline</span>
              </div>
              <form onSubmit={handlePredict}>
                <div className="form-grid">
                  <div className="field">
                    <label>Shipping Mode</label>
                    <select value={predForm.shipping_mode} onChange={(e) => setPredForm({ ...predForm, shipping_mode: e.target.value })}>
                      <option>First Class</option>
                      <option>Second Class</option>
                      <option>Standard Class</option>
                      <option>Same Day</option>
                    </select>
                  </div>
                  <div className="field">
                    <label>Market</label>
                    <select value={predForm.market} onChange={(e) => setPredForm({ ...predForm, market: e.target.value })}>
                      <option>LATAM</option>
                      <option>Europe</option>
                      <option>Pacific Asia</option>
                      <option>USCA</option>
                      <option>Africa</option>
                    </select>
                  </div>
                  <div className="field">
                    <label>Country ISO-3</label>
                    <input value={predForm.country_iso3} onChange={(e) => setPredForm({ ...predForm, country_iso3: e.target.value.toUpperCase() })} />
                  </div>
                  <div className="field">
                    <label>Scheduled Days</label>
                    <input type="number" value={predForm.days_shipment_scheduled} onChange={(e) => setPredForm({ ...predForm, days_shipment_scheduled: Number(e.target.value) })} />
                  </div>
                  <div className="field">
                    <label>Quantity</label>
                    <input type="number" value={predForm.order_item_quantity} onChange={(e) => setPredForm({ ...predForm, order_item_quantity: Number(e.target.value) })} />
                  </div>
                  <div className="field">
                    <label>Spend (USD)</label>
                    <input type="number" value={predForm.procurement_spend} onChange={(e) => setPredForm({ ...predForm, procurement_spend: Number(e.target.value) })} />
                  </div>
                  <div className="field">
                    <label>Order Month (1–12)</label>
                    <input type="number" min={1} max={12} value={predForm.order_month} onChange={(e) => setPredForm({ ...predForm, order_month: Number(e.target.value) })} />
                  </div>
                  <div className="field">
                    <label>World Bank LPI (1–5)</label>
                    <input type="number" step="0.1" min={1} max={5} value={predForm.lpi_overall} onChange={(e) => setPredForm({ ...predForm, lpi_overall: Number(e.target.value) })} />
                  </div>
                </div>
                <button type="submit" className="btn primary">Run Delay Risk Prediction</button>
              </form>
            </div>

            <div className="card card-teal" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
              <div className="card-title">Prediction Output</div>
              {predRes ? (
                <div style={{ padding: '12px 0' }}>
                  <div className="kpi-label">Predicted Delay Probability · {predRes.model_used}</div>
                  <div className="kpi-value champagne" style={{ fontSize: 42, margin: '10px 0' }}>
                    {predRes.delay_probability_pct}%
                  </div>
                  <div style={{ marginBottom: 14 }}>
                    <span className={tierPill(predRes.risk_tier)}>{predRes.risk_tier}</span>
                  </div>
                  <p style={{ fontSize: 13, color: 'var(--text-muted)' }}>{predRes.recommended_action}</p>
                </div>
              ) : (
                <p style={{ fontSize: 13, color: 'var(--text-muted)' }}>
                  Configure lane parameters and run inference to calculate live shipment delay probability from the trained model.
                </p>
              )}
            </div>
          </div>
        )}

        {/* 8. DEMAND FORECASTING */}
        {page === 'forecast' && data.forecast && (
          <>
            <div className="grid-kpi">
              <div className="card card-accent" style={{ marginBottom: 0 }}>
                <div className="kpi-label">Best Model</div>
                <div className="kpi-value" style={{ fontSize: 18 }}>{data.forecast.metrics.best_model}</div>
              </div>
              <div className="card" style={{ marginBottom: 0 }}>
                <div className="kpi-label">MAE</div>
                <div className="kpi-value">{data.forecast.metrics.best_mae}</div>
              </div>
              <div className="card" style={{ marginBottom: 0 }}>
                <div className="kpi-label">RMSE</div>
                <div className="kpi-value">{data.forecast.metrics.best_rmse}</div>
              </div>
              <div className="card card-teal" style={{ marginBottom: 0 }}>
                <div className="kpi-label">MAPE</div>
                <div className="kpi-value champagne">{fmtPct(data.forecast.metrics.best_mape_pct)}</div>
              </div>
            </div>
            <div className="card">
              <div className="card-title">Historical Demand, Chronological Validation &amp; 6-Month Forecast</div>
              <ResponsiveContainer width="100%" height={330}>
                <LineChart data={data.forecast.series}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                  <XAxis dataKey="year_month" tick={{ fontSize: 10, fill: 'var(--text-muted)' }} />
                  <YAxis tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
                  <Tooltip contentStyle={tooltipStyle} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Line type="monotone" dataKey="actual_demand_units" name="Actual Units" stroke={secondaryChart} strokeWidth={2.2} />
                  <Line type="monotone" dataKey="forecast_demand_units" name="Forecast Units" stroke={primaryChart} strokeWidth={2.2} strokeDasharray="5 5" />
                  <Line type="monotone" dataKey="upper_bound" name="Upper 95% CI" stroke={champagne} dot={false} strokeDasharray="2 2" />
                  <Line type="monotone" dataKey="lower_bound" name="Lower 95% CI" stroke={champagne} dot={false} strokeDasharray="2 2" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </>
        )}

        {/* 9. DATA MANAGEMENT */}
        {page === 'data' && (
          <>
            <div className="card card-accent">
              <div className="card-title">Upload &amp; Validate Custom CSV Dataset</div>
              <label className="btn primary" style={{ cursor: 'pointer' }}>
                <Upload size={15} /> Choose CSV File
                <input type="file" accept=".csv" style={{ display: 'none' }} onChange={handleUpload} />
              </label>
              {uploadRes && (
                <div style={{ marginTop: 14 }}>
                  <p style={{ fontSize: 13 }}>
                    <strong>{uploadRes.filename}</strong> — {uploadRes.row_count} rows × {uploadRes.column_count} cols | Completeness: <strong>{uploadRes.completeness_pct}%</strong>
                  </p>
                  <div className="table-wrap" style={{ marginTop: 10 }}>
                    <table>
                      <thead>
                        <tr>{uploadRes.columns.slice(0, 8).map((c: string) => <th key={c}>{c}</th>)}</tr>
                      </thead>
                      <tbody>
                        {uploadRes.preview_rows.slice(0, 5).map((r: any, idx: number) => (
                          <tr key={idx}>
                            {uploadRes.columns.slice(0, 8).map((c: string) => <td key={c}>{String(r[c] ?? '—')}</td>)}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
            <div className="card">
              <div className="card-title">Export Processed Analytical Datasets (CSV)</div>
              <div className="controls">
                {['suppliers', 'procurement_categories', 'inventory', 'corridors', 'shipment_predictions', 'demand_forecast', 'stockout_risk'].map((ds) => (
                  <a key={ds} className="btn" href={`/api/export/${ds}`} download>
                    <Download size={14} /> {ds}.csv
                  </a>
                ))}
              </div>
            </div>
          </>
        )}

        {/* 10. PIPELINE MONITORING */}
        {page === 'pipelines' && data.pipelines && (
          <>
            <div className="grid-kpi">
              <div className="card card-accent" style={{ marginBottom: 0 }}>
                <div className="kpi-label">Latest Status</div>
                <div className="kpi-value" style={{ fontSize: 18 }}>{data.pipelines.latest_run.status}</div>
              </div>
              <div className="card" style={{ marginBottom: 0 }}>
                <div className="kpi-label">Records Processed</div>
                <div className="kpi-value">{data.pipelines.latest_run.processed_records}</div>
              </div>
              <div className="card" style={{ marginBottom: 0 }}>
                <div className="kpi-label">Completeness</div>
                <div className="kpi-value">{fmtPct(data.pipelines.data_quality.completeness_score_pct)}</div>
              </div>
              <div className="card card-teal" style={{ marginBottom: 0 }}>
                <div className="kpi-label">Storage Mode</div>
                <div className="kpi-value" style={{ fontSize: 16 }}>{data.pipelines.storage_mode}</div>
              </div>
            </div>
            <div className="card">
              <div className="card-title">Orchestrator Run History</div>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Run ID</th>
                      <th>Started At</th>
                      <th>Status</th>
                      <th>Duration</th>
                      <th>Rows</th>
                      <th>Origin</th>
                      <th>Best AUC</th>
                      <th>Forecast MAPE</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.pipelines.history.map((h: any) => (
                      <tr key={h.run_id}>
                        <td>{h.run_id}</td>
                        <td>{String(h.started_at).slice(0, 19)}</td>
                        <td><span className={tierPill(h.status)}>{h.status}</span></td>
                        <td>{h.duration_seconds}s</td>
                        <td>{h.processed_records}</td>
                        <td>{h.data_origin}</td>
                        <td>{h.best_delay_auc}</td>
                        <td>{fmtPct(h.best_forecast_mape_pct)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}

        {/* 11. MODEL PERFORMANCE */}
        {page === 'models' && data.models && (
          <>
            <div className="grid-2">
              <div className="card card-accent">
                <div className="card-title">Delay Prediction Comparison (Chronological 80/20)</div>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Model</th>
                        <th>Accuracy</th>
                        <th>Precision</th>
                        <th>Recall</th>
                        <th>F1</th>
                        <th>ROC-AUC</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.models.delay_prediction.model_comparison?.map((m: any) => (
                        <tr key={m.model_name}>
                          <td><strong>{m.model_name}</strong></td>
                          <td>{m.accuracy}</td>
                          <td>{m.precision}</td>
                          <td>{m.recall}</td>
                          <td>{m.f1_score}</td>
                          <td><strong style={{ color: 'var(--accent)' }}>{m.roc_auc}</strong></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
              <div className="card card-teal">
                <div className="card-title">Demand Forecasting Comparison (6M Holdout)</div>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Model</th>
                        <th>MAE</th>
                        <th>RMSE</th>
                        <th>MAPE %</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.models.demand_forecasting.model_comparison?.map((m: any) => (
                        <tr key={m.model_name}>
                          <td><strong>{m.model_name}</strong></td>
                          <td>{m.mae}</td>
                          <td><strong>{m.rmse}</strong></td>
                          <td><strong style={{ color: 'var(--accent)' }}>{fmtPct(m.mape_pct)}</strong></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
            <div className="card">
              <div className="card-title">Top Delay Risk Feature Importances</div>
              <ResponsiveContainer width="100%" height={290}>
                <BarChart data={data.models.delay_prediction.top_features?.slice(0, 10)} layout="vertical" margin={{ left: 80 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                  <XAxis type="number" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
                  <YAxis type="category" dataKey="feature" width={175} tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
                  <Tooltip contentStyle={tooltipStyle} />
                  <Bar dataKey="importance" fill={primaryChart} radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </>
        )}

        {/* 12. ABOUT NEXUS */}
        {page === 'about' && (
          <div className="card card-accent">
            <div className="card-title">About NEXUS — Global Supply Chain &amp; Procurement Intelligence Platform</div>
            <p style={{ fontSize: 13.5, marginBottom: 14 }}>
              NEXUS is an end-to-end enterprise intelligence product combining ETL pipelines, SQLite/PostgreSQL star-schema warehousing,
              Snowflake Bronze/Silver/Gold DDL, dbt modeling, AWS S3 artifact mirroring, Power BI &amp; Tableau reporting blueprints,
              leak-free ML delay prediction, chronological demand forecasting, and a FastAPI + React Control Tower.
            </p>
            <div className="notice">
              <strong>Strict Provenance Policy:</strong> Every figure is explicitly classified as <code>REAL_SOURCE</code> (DataCo / World Bank LPI),
              <code>DERIVED_ANALYTICAL</code> (scores, HHI, fulfillment hubs), <code>SIMULATED_SCENARIO</code> (opening stock balances or fallback test data),
              or <code>PREDICTED_VALUE</code> (ML model probabilities &amp; forecasts).
            </div>
            <p style={{ fontSize: 12.5, color: 'var(--text-muted)' }}>
              Licenses: DataCo Smart Supply Chain (CC BY 4.0) · World Bank LPI Open Data (CC BY 4.0) · Kaggle Supply Chain Analysis (CC0).
            </p>
          </div>
        )}
      </main>

      <footer className="footer">
        <span><strong>NEXUS</strong> · Global Supply Chain &amp; Procurement Intelligence</span>
        <span>Midnight Navy · Muted Teal · Champagne Design System</span>
      </footer>
    </div>
  );
}
