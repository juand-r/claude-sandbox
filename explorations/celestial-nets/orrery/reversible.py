"""Memory-free backpropagation through kick-drift (second-order) networks by time reversal.

Forward, layer l:   v_l = v_{l-1} + dt * f_l(q_{l-1}, *aux)     (kick)
                    q_l = q_{l-1} + dt * v_l                     (drift)
Reverse:            q_{l-1} = q_l - dt * v_l
                    v_{l-1} = v_l - dt * f_l(q_{l-1}, *aux)

The forward pass stores no activations, only the final state. The backward pass walks
the layers in reverse, rebuilding each input from the output and back-propagating
through one layer at a time. Activation memory is O(1) in depth instead of O(depth).
In floating point the reconstruction is exact only up to rounding; the error is reported
by `reconstruction_error`.

Adjoint recursion (gq, gv = dLoss/dq_l, dLoss/dv_l):
    gv_tot   = gv + dt * gq             (q_l depends on v_l through the drift)
    gq_prev  = gq + J_f(q_{l-1})^T (dt * gv_tot)
    gv_prev  = gv_tot
"""
import torch


class _ReversibleKD(torch.autograd.Function):
    @staticmethod
    def forward(ctx, layers, dt, n_aux, q, v, *rest):
        aux = rest[:n_aux]
        with torch.no_grad():
            for layer in layers:
                v = v + dt * layer(q, *aux)
                q = q + dt * v
        ctx.layers, ctx.dt, ctx.n_aux = layers, dt, n_aux
        ctx.save_for_backward(q, v, *aux)
        return q, v

    @staticmethod
    def backward(ctx, gq, gv):
        layers, dt, n_aux = ctx.layers, ctx.dt, ctx.n_aux
        q, v, *aux = ctx.saved_tensors
        gq = torch.zeros_like(q) if gq is None else gq
        gv = torch.zeros_like(v) if gv is None else gv
        aux_grads = [torch.zeros_like(a) for a in aux]
        param_grads = []
        for layer in reversed(layers):
            params = [p for p in layer.parameters() if p.requires_grad]
            with torch.no_grad():
                q_prev = q - dt * v
            with torch.enable_grad():
                qp = q_prev.detach().requires_grad_(True)
                aux_r = [a.detach().requires_grad_(a.requires_grad) for a in aux]
                f = layer(qp, *aux_r)
                gv_tot = gv + dt * gq
                inputs = [qp] + [a for a in aux_r if a.requires_grad] + params
                grads = torch.autograd.grad(f, inputs, grad_outputs=dt * gv_tot, allow_unused=True)
            grads = [torch.zeros_like(x) if g is None else g for g, x in zip(grads, inputs)]
            gq = gq + grads[0]
            k = 1
            for i, a in enumerate(aux_r):
                if a.requires_grad:
                    aux_grads[i] = aux_grads[i] + grads[k]
                    k += 1
            param_grads.append(grads[k:])
            with torch.no_grad():
                v = v - dt * f.detach()
                q = q_prev
            gv = gv_tot
        flat = [g for layer_grads in reversed(param_grads) for g in layer_grads]
        return (None, None, None, gq, gv, *aux_grads, *flat)


def reversible_kick_drift(layers, q, v, aux=(), dt=1.0):
    """Run the kick-drift network with O(1)-in-depth activation memory.

    layers: sequence of modules, each called as layer(q, *aux) -> force with q's shape.
    aux: tensors every layer reads but no layer changes (e.g. the bodies' masses).
    """
    params = [p for layer in layers for p in layer.parameters() if p.requires_grad]
    return _ReversibleKD.apply(list(layers), dt, len(aux), q, v, *aux, *params)


def kick_drift(layers, q, v, aux=(), dt=1.0):
    """The same network with ordinary autograd (stores every layer's activations)."""
    for layer in layers:
        v = v + dt * layer(q, *aux)
        q = q + dt * v
    return q, v


@torch.no_grad()
def reconstruction_error(layers, q0, v0, aux=(), dt=1.0):
    """Run forward, then backward in time; return the max abs error of the rebuilt input."""
    q, v = kick_drift(layers, q0, v0, aux, dt)
    for layer in reversed(list(layers)):
        q = q - dt * v
        v = v - dt * layer(q, *aux)
    return (q - q0).abs().max().item(), (v - v0).abs().max().item()
