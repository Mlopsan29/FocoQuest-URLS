// Botón "Subir": aparece al bajar la página y vuelve al principio al pulsarlo
document.addEventListener("DOMContentLoaded", function () {
    var boton = document.getElementById("btn-subir");
    if (!boton) {
        return;
    }
    window.addEventListener("scroll", function () {
        if (window.scrollY > 200) {
            boton.style.display = "block";
        } else {
            boton.style.display = "none";
        }
    });
    boton.addEventListener("click", function () {
        window.scrollTo({ top: 0, behavior: "smooth" });
    });
});
