import { useEffect, useRef } from "react";
import { init, use } from "echarts/core";
import { BarChart, PieChart, LineChart } from "echarts/charts";
import {
  GridComponent,
  LegendComponent,
  TooltipComponent,
  TitleComponent,
} from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";
use([
  BarChart,
  PieChart,
  LineChart,
  GridComponent,
  LegendComponent,
  TooltipComponent,
  TitleComponent,
  CanvasRenderer,
]);
const exams = ["CIA 1", "CIA 2", "SEM"];
const palette = ["#95a7ff", "#55daca", "#c0a0ff", "#ffbf75", "#ff8297"];
const ink = "#bec5d8";
const tooltipStyle = {
  backgroundColor: "#20202b",
  borderColor: "#414152",
  textStyle: { color: "#f4f4fa" },
};
function options(kind, data) {
  const legend = {
    bottom: 0,
    icon: "circle",
    itemWidth: 10,
    itemHeight: 10,
    itemGap: 20,
    textStyle: { color: ink },
  };
  const style = {
    color: palette,
    animationDuration: 350,
    textStyle: { fontFamily: "Segoe UI, sans-serif", color: ink },
  };
  if (["distribution", "outcomes"].includes(kind)) {
    const total = data.reduce((a, b) => a + b, 0);
    if (!total) return null;
    const pass = kind === "outcomes",
      labels = pass
        ? ["Pass", "Fail"]
        : ["90–100%", "80–89%", "70–79%", "60–69%", "Below 60%"];
    return {
      ...style,
      color: pass ? [palette[1], palette[4]] : palette,
      legend: { ...legend, itemGap: 12 },
      title: {
        text: String(total),
        subtext: "Students",
        top: "30%",
        left: "center",
        textStyle: { fontSize: 25, color: "#ffffff" },
        itemGap: 4,
      },
      tooltip: { ...tooltipStyle, trigger: "item", renderMode: "richText" },
      series: [
        {
          type: "pie",
          radius: ["52%", "72%"],
          center: ["50%", "40%"],
          label: { show: false },
          padAngle: 2,
          data: labels.map((name, i) => ({ name, value: data[i] })),
        },
      ],
    };
  }
  const subjects = kind === "subjects",
    forecast = kind === "forecast",
    bar = kind === "bar";
  const values = forecast ? data.actual : data;
  if (
    !(subjects
      ? data.some((r) => r.values.some((v) => v != null))
      : values.some((v) => v != null))
  )
    return null;
  const category = {
    type: "category",
    data: subjects ? data.map((r) => r.name) : exams,
    axisTick: { show: false },
    axisLine: { show: false },
    axisLabel: {
      color: ink,
      interval: 0,
      width: 85,
      overflow: "truncate",
      margin: 13,
    },
  };
  const value = {
    type: "value",
    min: 0,
    max: 100,
    interval: 25,
    axisLabel: { color: ink, formatter: "{value}%" },
    splitLine: {
      lineStyle: { type: "dashed", color: "#393943" },
    },
  };
  const line = {
    type: "line",
    symbol: "circle",
    symbolSize: 10,
    lineStyle: { width: 3 },
    label: {
      show: true,
      position: "top",
      fontWeight: 600,
      color: "#bcc7ff",
      formatter: (p) => p.value.toFixed(1) + "%",
    },
  };
  const series: any[] = subjects
    ? exams.map((name, i) => ({
        name,
        type: "bar",
        barMaxWidth: 10,
        itemStyle: { borderRadius: [0, 4, 4, 0] },
        data: data.map((r) => ({ value: r.values[i], name: r.name })),
      }))
    : bar
      ? [
          {
            type: "bar",
            barMaxWidth: 52,
            colorBy: "data",
            itemStyle: { borderRadius: [6, 6, 0, 0] },
            data: values,
          },
        ]
      : [
          {
            ...line,
            name: "Actual",
            areaStyle: { opacity: 0.08 },
            data: values,
          },
        ];
  if (forecast)
    series.push({
      ...line,
      name: "Predicted",
      lineStyle: { type: "dashed", width: 3 },
      data: values.map((v, i) =>
        i === data.p.index ? data.p.percent : i === data.p.index - 1 ? v : null,
      ),
      label: {
        ...line.label,
        color: "#74e3d1",
        formatter: (p) =>
          p.dataIndex === data.p.index ? p.value.toFixed(1) + "%" : "",
      },
    });
  return {
    ...style,
    legend: subjects || forecast ? legend : undefined,
    tooltip: {
      ...tooltipStyle,
      trigger: "axis",
      renderMode: "richText",
      confine: true,
      valueFormatter: (v) => (typeof v === "number" ? v.toFixed(1) + "%" : "—"),
    },
    grid: {
      left: 8,
      right: 22,
      top: 30,
      bottom: subjects || forecast ? 48 : 14,
      outerBoundsMode: "same",
      outerBoundsContain: "axisLabel",
    },
    xAxis: subjects ? value : category,
    yAxis: subjects
      ? {
          ...category,
          inverse: true,
          axisLabel: {
            ...category.axisLabel,
            formatter: (_, i) => data[i].name,
          },
        }
      : value,
    series,
  };
}
export default function Plot({ kind, data }) {
  const ref = useRef<HTMLDivElement>(null);
  const option = options(kind, data);
  useEffect(() => {
    if (!ref.current || !option) return;
    const chart = init(ref.current);
    chart.setOption(option as any);
    const watch = new ResizeObserver(() => chart.resize());
    watch.observe(ref.current);
    return () => {
      watch.disconnect();
      chart.dispose();
    };
  }, [kind, data]);
  return option ? (
    <div
      ref={ref}
      style={{
        height:
          kind === "subjects" ? Math.max(255, data.length * 43 + 70) : 255,
      }}
    />
  ) : (
    <div className="empty">
      {kind === "outcomes"
        ? "No comparable results with passing criteria"
        : "No recorded scores"}
    </div>
  );
}
