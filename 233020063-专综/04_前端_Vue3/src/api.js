// 统一封装后端接口。开发期后端运行在 8081（避免与旧 8080 实例冲突），
// 通过 @CrossOrigin 允许跨域直连；生产环境可改回 '/api' 由代理转发。
const BASE = 'http://localhost:8081/api'

async function get(path, params = {}) {
  const qs = new URLSearchParams()
  for (const [k, v] of Object.entries(params || {})) {
    if (v === null || v === undefined || v === '') continue
    qs.append(k, v)
  }
  const q = qs.toString()
  const url = q ? `${BASE}${path}?${q}` : `${BASE}${path}`
  const res = await fetch(url)
  if (!res.ok) throw new Error(`请求失败 ${res.status}: ${url}`)
  const json = await res.json()
  // 后端统一返回 { code, message, data }
  return json.data
}

// 部分站点（房天下列表页）使用懒加载，抓到的是 loading160_120.gif 这类占位图而非房源实拍。
// 统一在展示层过滤，避免把「加载中」占位图当成真实图片渲染。
export function isRealImage(url) {
  if (!url || typeof url !== 'string') return false
  const u = url.trim()
  if (!/^(https?:)?\/\//i.test(u)) return false
  return !/loading|placeholder|default_?img|nopic|noimg|blank\.gif|spacer|1x1/i.test(u)
}

export const api = {
  regionAvgPrice: (city) => get('/region/avg-price', { city }),
  layoutDistribution: (city, district) => get('/layout/distribution', { city, district }),
  communityTop10: (city, district) => get('/community/top10', { city, district }),
  popularLayout: (city) => get('/layout/popular', { city }),
  monthlyTrend: (city, months = 6) => get('/trend/monthly', { city, months }),
  houses: (params) => get('/houses', params),
  predictPrice: (city) => get('/predict/price', { city }),
  cities: () => get('/cities'),

  // PySpark 深度分析层（由 analysis_job.py / Spark MLlib 离线计算）
  analysisOverview: (city) => get('/analysis/overview', { city }),
  modelEval: () => get('/analysis/model-eval'),
  featureWeights: () => get('/analysis/feature-weights'),
  clusters: () => get('/analysis/clusters'),
  correlations: (city) => get('/analysis/correlations', { city }),
  dispersion: (city) => get('/analysis/dispersion', { city }),
  outliers: (city) => get('/analysis/outliers', { city })
}
