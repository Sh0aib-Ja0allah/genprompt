'use strict';

// Sends a finished invoice's total to the bookkeeping service.
const { invoiceTotal } = require('./invoice');

const ENDPOINT = process.env.BOOKSYNC_URL || 'https://api.booksync.invalid/v1/invoices';

async function notifyTotal(invoice, token = process.env.BOOKSYNC_TOKEN) {
  try {
    const res = await fetch(ENDPOINT, {
      method: 'POST',
      headers: { authorization: `Bearer ${token}`, 'content-type': 'application/json' },
      body: JSON.stringify({ id: invoice.id, totalCents: invoiceTotal(invoice) }),
    });
    return res.ok;
  } catch (e) {
    return false;
  }
}

module.exports = { notifyTotal };
