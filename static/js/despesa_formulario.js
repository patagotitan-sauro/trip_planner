// RN-37/RN-38: the optional fields of the expense form follow the currency and the payment
// method. The server applies the same rules, so this only avoids a round trip.
(function () {
  "use strict";

  var MOEDA_CASA = "BRL";
  var FORMAS_COM_SALDO = ["cartao_pre_pago", "dinheiro"];

  function campo(nome) {
    return document.querySelector('[name="' + nome + '"]');
  }

  // Hides the label of a field, or the element itself when it is not inside a label.
  function mostrar(elemento, visivel) {
    if (!elemento) {
      return;
    }
    var alvo = elemento.closest("label") || elemento;
    alvo.hidden = !visivel;
  }

  // The list carries every group of the trip; only the ones of the chosen currency stay.
  function filtrarGrupos(grupo, moeda) {
    if (!grupo) {
      return 0;
    }
    var visiveis = 0;
    Array.prototype.forEach.call(grupo.options, function (opcao) {
      if (opcao.value === "") {
        return;
      }
      var combina = opcao.value.split("|")[1] === moeda;
      opcao.hidden = !combina;
      opcao.disabled = !combina;
      if (combina) {
        visiveis += 1;
      }
    });
    if (grupo.selectedIndex >= 0 && grupo.options[grupo.selectedIndex].disabled) {
      grupo.value = "";
    }
    return visiveis;
  }

  function atualizar() {
    var moeda = campo("moeda");
    var forma = campo("forma_pagamento");
    var situacao = campo("situacao");
    if (!moeda || !forma) {
      return;
    }
    // RN-41: a planned expense has no payment method yet, so the payment fields are hidden.
    var planejado = !!situacao && situacao.value === "planejado";
    var estrangeira = moeda.value !== MOEDA_CASA;
    var comSaldo = !planejado && estrangeira && FORMAS_COM_SALDO.indexOf(forma.value) !== -1;
    var grupo = campo("grupo_de_moeda");
    var visiveis = filtrarGrupos(grupo, moeda.value);
    var usandoSaldo = comSaldo && visiveis > 0 && grupo.value !== "";
    var pedeCotacao = estrangeira && !usandoSaldo;

    mostrar(forma, !planejado);
    // RN-39: with a balance chosen, the rate comes from the group, so the field is hidden.
    mostrar(campo("cotacao"), pedeCotacao);
    mostrar(grupo, comSaldo && visiveis > 0);
    // RN-40: the suggestion only makes sense when the rate is asked.
    mostrar(document.getElementById("botao-sugerir-cotacao"), pedeCotacao);
    mostrar(document.getElementById("ajuda-sugerir-cotacao"), pedeCotacao);
  }

  document.addEventListener("DOMContentLoaded", function () {
    var moeda = campo("moeda");
    var forma = campo("forma_pagamento");
    if (!moeda || !forma) {
      return;
    }
    moeda.addEventListener("change", atualizar);
    forma.addEventListener("change", atualizar);
    var situacao = campo("situacao");
    if (situacao) {
      situacao.addEventListener("change", atualizar);
    }
    var grupo = campo("grupo_de_moeda");
    if (grupo) {
      grupo.addEventListener("change", atualizar);
    }
    atualizar();
  });
})();
