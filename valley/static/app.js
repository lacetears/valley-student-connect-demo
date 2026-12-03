'use strict';

const canvas = document.querySelector('#trend-chart');
const details = document.querySelector('#trend-data');

if (canvas && details && canvas.getContext('2d')) {
  const context = canvas.getContext('2d');
  const points = [...details.querySelectorAll('tbody tr')].map(row => ({
    label: row.querySelector('th').textContent,
    rate: Number(row.dataset.rate),
  }));
  const formatter = new Intl.NumberFormat(document.documentElement.lang);
  canvas.hidden = false;
  details.open = false;

  function drawTrend() {
    const { width, height } = canvas.getBoundingClientRect();
    const scale = window.devicePixelRatio || 1;
    canvas.width = width * scale;
    canvas.height = height * scale;
    context.setTransform(scale, 0, 0, scale, 0, 0);

    const left = 39;
    const right = width - 17;
    const top = 18;
    const bottom = height - 28;
    const rates = points.map(point => point.rate);
    const maximum = Math.min(100, Math.ceil((Math.max(...rates) + 1) / 2) * 2);
    const minimum = Math.max(0, Math.min(maximum - 6, Math.floor((Math.min(...rates) - 1) / 2) * 2));
    const y = rate => bottom - (bottom - top) * (rate - minimum) / (maximum - minimum);
    const x = index => points.length === 1 ? (left + right) / 2 : left + (right - left) * index / (points.length - 1);

    context.font = '12px system-ui';
    context.textBaseline = 'middle';
    context.textAlign = 'right';
    for (let i = 0; i <= 3; i += 1) {
      const rate = minimum + i * (maximum - minimum) / 3;
      context.beginPath();
      context.strokeStyle = '#dce5e8';
      context.lineWidth = 1;
      context.moveTo(left, y(rate));
      context.lineTo(right, y(rate));
      context.stroke();
      context.fillStyle = '#506573';
      context.fillText(formatter.format(rate) + '%', left - 6, y(rate));
    }

    if (points.length > 1) {
      context.beginPath();
      context.moveTo(x(0), bottom);
      points.forEach((point, index) => context.lineTo(x(index), y(point.rate)));
      context.lineTo(x(points.length - 1), bottom);
      context.closePath();
      context.fillStyle = '#e5f3f0';
      context.fill();

      context.beginPath();
      context.moveTo(x(0), y(points[0].rate));
      points.slice(1).forEach((point, index) => context.lineTo(x(index + 1), y(point.rate)));
      context.strokeStyle = '#08736a';
      context.lineWidth = 2.5;
      context.stroke();
    }

    context.textAlign = 'center';
    points.forEach((point, index) => {
      context.beginPath();
      context.arc(x(index), y(point.rate), 3.5, 0, 2 * Math.PI);
      context.fillStyle = '#08736a';
      context.fill();
      context.fillStyle = '#506573';
      context.fillText(point.label, x(index), bottom + 16);
    });
  }

  new ResizeObserver(drawTrend).observe(canvas);
}
