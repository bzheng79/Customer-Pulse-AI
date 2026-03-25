import jsPDF from 'jspdf';
import { Client } from '@/data/mockData';

/**
 * Export portfolio overview to PDF - using jsPDF directly
 */
export async function exportPortfolioPDF(clients: Client[]): Promise<void> {
  const pdf = new jsPDF('l', 'mm', 'a4'); // landscape
  const pageWidth = pdf.internal.pageSize.getWidth();
  const pageHeight = pdf.internal.pageSize.getHeight();
  const margin = 15;
  const contentWidth = pageWidth - 2 * margin;
  let y = margin;

  // Title
  pdf.setFontSize(18);
  pdf.setFont('helvetica', 'bold');
  pdf.text('Portfolio Overview', margin, y);
  y += 10;

  // Summary info
  const active = clients.filter((c) => !c.archived);
  const avgSentiment = active.length > 0 ? (active.reduce((s, c) => s + c.sentimentScore, 0) / active.length * 100).toFixed(0) : 0;
  const highRisk = active.filter((c) => c.risk === "high").length;
  const totalActions = active.reduce((s, c) => s + c.openActions, 0);

  pdf.setFontSize(10);
  pdf.setFont('helvetica', 'normal');
  pdf.text(`Total Clients: ${active.length}  |  Avg Sentiment: ${avgSentiment}%  |  High Risk: ${highRisk}  |  Open Actions: ${totalActions}`, margin, y);
  y += 12;

  // Table Header
  const colWidths = [60, 25, 25, 25, 35, 35];
  const headers = ['Client', 'Tier', 'Sentiment', 'Risk', 'Last Contact', 'Owner'];

  pdf.setFillColor(240, 240, 240);
  pdf.rect(margin, y - 3, contentWidth, 8, 'F');
  pdf.setFontSize(9);
  pdf.setFont('helvetica', 'bold');

  let x = margin;
  headers.forEach((header, i) => {
    pdf.text(header, x + 2, y + 1);
    x += colWidths[i];
  });
  y += 8;

  // Table Rows
  pdf.setFont('helvetica', 'normal');
  const maxRows = 10; // Limit rows per page

  for (let i = 0; i < Math.min(active.length, maxRows); i++) {
    const client = active[i];

    // Check if we need a new page
    if (y > pageHeight - 20) {
      pdf.addPage();
      y = margin;
    }

    // Alternate row background
    if (i % 2 === 0) {
      pdf.setFillColor(250, 250, 250);
      pdf.rect(margin, y - 3, contentWidth, 7, 'F');
    }

    x = margin;
    const rowData = [
      client.name,
      client.tier,
      `${Math.round(client.sentimentScore * 100)}%`,
      client.risk.toUpperCase(),
      client.lastContact ? new Date(client.lastContact).toLocaleDateString() : 'N/A',
      client.owner
    ];

    rowData.forEach((cell, j) => {
      pdf.text(String(cell), x + 2, y);
      x += colWidths[j];
    });
    y += 7;
  }

  // Footer
  pdf.setFontSize(8);
  pdf.setTextColor(128);
  pdf.text(`Generated on ${new Date().toLocaleString()} - Page 1`, margin, pageHeight - 10);

  pdf.save('portfolio-overview.pdf');
}

/**
 * Export client meeting brief to PDF
 */
export async function exportClientBriefPDF(client: Client): Promise<void> {
  const pdf = new jsPDF('p', 'mm', 'a4');
  const pageWidth = pdf.internal.pageSize.getWidth();
  const margin = 20;
  const contentWidth = pageWidth - 2 * margin;
  let y = margin;

  // Title
  pdf.setFontSize(20);
  pdf.setFont('helvetica', 'bold');
  pdf.text('Client Meeting Brief', margin, y);
  y += 15;

  // Client Name
  pdf.setFontSize(16);
  pdf.text(client.name, margin, y);
  y += 10;

  // Client Info
  pdf.setFontSize(12);
  pdf.setFont('helvetica', 'normal');
  pdf.text(`Tier: ${client.tier}`, margin, y);
  y += 7;
  pdf.text(`Owner: ${client.owner}`, margin, y);
  y += 7;
  pdf.text(`Risk: ${client.risk.toUpperCase()}`, margin, y);
  y += 10;

  // AI Summary Section
  pdf.setFontSize(14);
  pdf.setFont('helvetica', 'bold');
  pdf.text('AI Summary', margin, y);
  y += 8;

  pdf.setFontSize(11);
  pdf.setFont('helvetica', 'normal');
  const summary = client.pulse?.summary || 'No summary available.';
  const summaryLines = pdf.splitTextToSize(summary, contentWidth);
  pdf.text(summaryLines, margin, y);
  y += summaryLines.length * 5 + 10;

  // Source Stats
  if (client.pulse?.sourceStats) {
    pdf.setFontSize(12);
    pdf.setFont('helvetica', 'bold');
    pdf.text('Message Sources', margin, y);
    y += 7;
    pdf.setFontSize(10);
    pdf.setFont('helvetica', 'normal');
    const stats = client.pulse.sourceStats;
    pdf.text(`Slack: ${stats.slack || 0} messages | Gmail: ${stats.gmail || 0} messages | Zoom: ${stats.zoom || 0} calls`, margin, y);
    y += 10;
  }

  // Risks Section
  if (client.pulse?.risks && client.pulse.risks.length > 0) {
    pdf.setFontSize(14);
    pdf.setFont('helvetica', 'bold');
    pdf.text('Risk Markers', margin, y);
    y += 8;
    pdf.setFontSize(10);
    pdf.setFont('helvetica', 'normal');
    client.pulse.risks.forEach((risk) => {
      const riskLines = pdf.splitTextToSize(`\u2022 ${risk}`, contentWidth);
      pdf.text(riskLines, margin, y);
      y += riskLines.length * 5 + 2;
    });
    y += 5;
  }

  // Action Items Section
  if (client.pulse?.actionItems && client.pulse.actionItems.length > 0) {
    if (y > 250) {
      pdf.addPage();
      y = margin;
    }

    pdf.setFontSize(14);
    pdf.setFont('helvetica', 'bold');
    pdf.text('Action Items', margin, y);
    y += 8;
    pdf.setFontSize(10);
    pdf.setFont('helvetica', 'normal');
    client.pulse.actionItems.forEach((item) => {
      const taskText = `\u2022 ${item.task}${item.owner ? ` (${item.owner})` : ''}${item.dueDate ? ` - Due: ${item.dueDate}` : ''}`;
      const taskLines = pdf.splitTextToSize(taskText, contentWidth);
      pdf.text(taskLines, margin, y);
      y += taskLines.length * 5 + 2;
    });
  }

  // Recent Messages Section
  if (client.messages && client.messages.length > 0) {
    if (y > 220) {
      pdf.addPage();
      y = margin;
    }

    pdf.setFontSize(14);
    pdf.setFont('helvetica', 'bold');
    pdf.text('Recent Messages', margin, y);
    y += 8;
    pdf.setFontSize(9);
    pdf.setFont('helvetica', 'normal');

    client.messages.slice(0, 10).forEach((msg) => {
      if (y > 270) {
        pdf.addPage();
        y = margin;
      }
      const msgHeader = `[${msg.source.toUpperCase()}] ${msg.sender} - ${msg.timestamp ? new Date(msg.timestamp).toLocaleDateString() : ''}`;
      pdf.setFont('helvetica', 'bold');
      pdf.text(msgHeader, margin, y);
      y += 5;
      pdf.setFont('helvetica', 'normal');
      const msgLines = pdf.splitTextToSize(msg.content || '', contentWidth);
      pdf.text(msgLines, margin, y);
      y += msgLines.length * 4 + 5;
    });
  }

  // Footer
  pdf.setFontSize(8);
  pdf.setTextColor(128);
  pdf.text(`Generated on ${new Date().toLocaleString()}`, margin, 285);

  pdf.save(`${client.name.replace(/\s+/g, '_')}_meeting_brief.pdf`);
}
