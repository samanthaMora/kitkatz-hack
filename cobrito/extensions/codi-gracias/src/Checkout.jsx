import '@shopify/ui-extensions/preact';
import {render} from 'preact';
import {useEffect, useRef, useState} from 'preact/hooks';

// Backend (AWS API Gateway + Lambda). Se despliega con CDK desde /infra.
const API_URL = 'https://sm0el0cj3j.execute-api.us-east-1.amazonaws.com';
const POLL_MS = 3000;

export default async () => {
  render(<CodiPayment />, document.body);
};

async function api(path, options = {}) {
  const token = await shopify.sessionToken.get();
  const res = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      Authorization: `Bearer ${token}`,
      'Content-Type': 'application/json',
    },
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data?.error?.message || 'No pudimos conectar con el servicio de cobro');
  }
  return {status: res.status, data};
}

function formatMoney(amount) {
  return new Intl.NumberFormat('es-MX', {style: 'currency', currency: 'MXN'}).format(Number(amount || 0));
}

function CodiPayment() {
  // En el editor del checkout no hay un pedido real: mostramos una vista previa.
  if (shopify.extension.editor) return <EditorPreview />;
  return <LivePayment />;
}

function EditorPreview() {
  if (payment?.mode === 'cod') {
    return (
      <s-section heading="Pagas con CoDi al recibir tu paquete">
        <s-stack gap="base">
          <s-stack direction="inline" gap="small-200" alignItems="center">
            <s-text>Total a pagar en la entrega:</s-text>
            <s-text type="strong">{formatMoney(payment?.amount)}</s-text>
          </s-stack>
          <s-text color="subdued">
            Sin efectivo y sin pagar por adelantado: cuando el repartidor llegue con tu paquete, te llegará la
            solicitud de cobro CoDi a la app de tu banco. La apruebas con tu huella y te entregan tu pedido.
          </s-text>
          {payment?.cod_phone ? (
            <s-banner tone="success" heading={`Te cobraremos al celular ${payment.cod_phone}`}>
              <s-text>Ten a la mano tu app bancaria cuando llegue tu paquete. Puedes cambiar el número abajo.</s-text>
            </s-banner>
          ) : null}
          <s-phone-field
            label="Celular ligado a tu banca móvil"
            type="mobile"
            value={phone}
            error={pushError}
            onInput={(e) => setPhone(e.currentTarget.value)}
          />
          <s-button variant={payment?.cod_phone ? 'secondary' : 'primary'} loading={sending} onClick={saveCodPhone}>
            {payment?.cod_phone ? 'Cambiar celular' : 'Guardar celular para el cobro'}
          </s-button>
        </s-stack>
      </s-section>
    );
  }

  return (
    <s-section heading="Termina tu pago con CoDi">
      <s-stack gap="base">
        <s-text color="subdued">
          Vista previa: aquí el cliente verá el total, podrá recibir el cobro en su app bancaria con su celular o
          escanear el código QR. El pedido se marca como pagado automáticamente.
        </s-text>
        <s-stack alignItems="center">
          <s-qr-code content="https://hackatonmexico.com" accessibilityLabel="Ejemplo de código QR CoDi" />
        </s-stack>
      </s-stack>
    </s-section>
  );
}

function LivePayment() {
  const orderId = shopify.orderConfirmation.value?.order?.id;
  const [state, setState] = useState('loading'); // loading | hidden | pending | paid | error
  const [payment, setPayment] = useState(null);
  const [error, setError] = useState('');
  const [phone, setPhone] = useState('');
  const [sending, setSending] = useState(false);
  const [pushError, setPushError] = useState('');
  const pollRef = useRef(null);

  // 1) Crear/obtener el cobro CoDi de este pedido (con reintentos mientras el pedido termina de crearse)
  useEffect(() => {
    if (!orderId) {
      setState('hidden');
      return;
    }
    let cancelled = false;
    (async () => {
      for (let attempt = 0; attempt < 10 && !cancelled; attempt++) {
        try {
          const {status, data} = await api('/api/checkout/payment', {
            method: 'POST',
            body: JSON.stringify({order_id: orderId}),
          });
          if (data.applicable === false) {
            setState('hidden');
            return;
          }
          if (status === 200 && data.payment) {
            setPayment(data.payment);
            setState(data.payment.status === 'PAID' ? 'paid' : 'pending');
            return;
          }
        } catch (err) {
          if (attempt >= 3) {
            console.error('CoDi:', err.message);
            setError('Hubo un problema al generar tu cobro.');
            setState('error');
            return;
          }
        }
        await new Promise((r) => setTimeout(r, 2000));
      }
      if (!cancelled) {
        setError('Tu pedido aún se está procesando.');
        setState('error');
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [orderId]);

  // 2) Mientras esté pendiente, revisamos el estado cada pocos segundos (en pago al recibir no hace falta)
  useEffect(() => {
    if (state !== 'pending' || payment?.mode === 'cod') return undefined;
    pollRef.current = setInterval(async () => {
      try {
        const {data} = await api(`/api/checkout/status?order_id=${encodeURIComponent(orderId)}`);
        if (data.payment) {
          setPayment(data.payment);
          if (data.payment.status === 'PAID') setState('paid');
        }
      } catch (_) {
        // reintenta en el siguiente ciclo
      }
    }, POLL_MS);
    return () => clearInterval(pollRef.current);
  }, [state, orderId, payment?.mode]);

  async function saveCodPhone() {
    setPushError('');
    const digits = phone.replace(/\D/g, '').slice(-10);
    if (digits.length !== 10) {
      setPushError('Escribe los 10 dígitos de tu celular');
      return;
    }
    setSending(true);
    try {
      const {data} = await api('/api/checkout/cod-phone', {
        method: 'POST',
        body: JSON.stringify({order_id: orderId, phone: digits}),
      });
      setPayment(data.payment);
      setPhone('');
    } catch (err) {
      setPushError(err.message);
    } finally {
      setSending(false);
    }
  }

  async function sendPush() {
    setPushError('');
    const digits = phone.replace(/\D/g, '').slice(-10);
    if (digits.length !== 10) {
      setPushError('Escribe los 10 dígitos de tu celular');
      return;
    }
    setSending(true);
    try {
      const {data} = await api('/api/checkout/push', {
        method: 'POST',
        body: JSON.stringify({order_id: orderId, phone: digits}),
      });
      setPayment(data.payment);
    } catch (err) {
      setPushError(err.message);
    } finally {
      setSending(false);
    }
  }

  if (state === 'hidden') return null;

  if (state === 'loading') {
    return (
      <s-section heading="Paga con CoDi">
        <s-stack direction="inline" gap="base" alignItems="center">
          <s-spinner accessibilityLabel="Generando tu cobro CoDi" />
          <s-text>Generando tu cobro CoDi…</s-text>
        </s-stack>
      </s-section>
    );
  }

  if (state === 'error') {
    return (
      <s-banner heading="No pudimos generar tu cobro CoDi" tone="critical">
        <s-text>{error} La tienda se pondrá en contacto contigo para completar el pago.</s-text>
      </s-banner>
    );
  }

  if (state === 'paid') {
    return (
      <s-banner heading="¡Pago recibido con CoDi!" tone="success">
        <s-text>
          Recibimos {formatMoney(payment?.amount)} y tu pedido {payment?.order_name || ''} ya está confirmado. ¡Gracias!
        </s-text>
      </s-banner>
    );
  }

  return (
    <s-section heading="Termina tu pago con CoDi">
      <s-stack gap="base">
        <s-stack direction="inline" gap="small-200" alignItems="center">
          <s-text>Total a pagar:</s-text>
          <s-text type="strong">{formatMoney(payment?.amount)}</s-text>
          <s-badge tone="warning">Pendiente</s-badge>
        </s-stack>

        <s-text color="subdued">
          Pago instantáneo desde tu banco, sin comisiones y sin compartir datos de tu tarjeta.
        </s-text>

        <s-divider />

        <s-heading>Opción 1 · Recibe el cobro en tu app bancaria</s-heading>
        {payment?.push_sent_to ? (
          <s-banner tone="info" heading={`Enviamos la solicitud al celular ${payment.push_sent_to}`}>
            <s-text>Abre la app de tu banco y apruébala con tu huella o NIP. Esta página se actualiza sola.</s-text>
          </s-banner>
        ) : null}
        <s-phone-field
          label="Celular ligado a tu banca móvil"
          type="mobile"
          value={phone}
          error={pushError}
          onInput={(e) => setPhone(e.currentTarget.value)}
        />
        <s-button variant="primary" loading={sending} onClick={sendPush}>
          {payment?.push_sent_to ? 'Reenviar solicitud de cobro' : 'Enviar cobro a mi app bancaria'}
        </s-button>

        <s-divider />

        <s-heading>Opción 2 · Escanea el código desde la app de tu banco</s-heading>
        {payment?.qr_string ? (
          <s-stack alignItems="center">
            <s-qr-code content={payment.qr_string} accessibilityLabel="Código QR de cobro CoDi" />
          </s-stack>
        ) : null}

        <s-stack direction="inline" gap="small-200" alignItems="center">
          <s-spinner size="small" accessibilityLabel="Esperando el pago" />
          <s-text color="subdued">Esperando tu pago… se confirmará aquí automáticamente.</s-text>
        </s-stack>
      </s-stack>
    </s-section>
  );
}
