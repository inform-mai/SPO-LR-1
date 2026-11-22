from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.core.exceptions import PermissionDenied
from django.views.decorators.http import require_POST
from .forms import ReservationForm
from .models import Equipment, Reservation


@login_required
def reservation_list(request):
    equipment_id = request.GET.get('equipment')
    start_date = request.GET.get('start_date')
    confirmed = request.GET.get('confirmed')
    items = Reservation.objects.filter(user=request.user).select_related(
        "equipment"
    ).order_by("start")
    if equipment_id:
        items = items.filter(equipment_id=equipment_id)
    if start_date:
        items = items.filter(start_date=start_date)
    if confirmed == "true":
        items = items.filter(confirmed=True)
    elif confirmed == "false":
        items = items.filter(confirmed=False)

    equipments = Equipment.objects.all()

    return render(request, "booking/list.html", {"items": items, "equipments": equipments})


@login_required
def reservation_create(request):
    form = ReservationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.user = request.user
        obj.save()
        return redirect("reservation_list")
    return render(request, "booking/form.html", {"form": form})


@login_required
def reservation_edit(request, pk):
    item = get_object_or_404(Reservation, pk=pk)
    if item.user != request.user:
        raise PermissionDenied("Доступ запрещён. Чужая бронь")
    form = ReservationForm(request.POST or None, instance=item)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("reservation_list")
    return render(request, "booking/form.html", {"form": form})


@login_required
@require_POST
def reservation_delete(request, pk):
    item = get_object_or_404(Reservation, pk=pk)
    if item.user != request.user:
        raise PermissionDenied("Доступ запрещён. Чужая бронь")
    item.delete()
    return redirect("reservation_list")


@login_required
@require_POST
def reservation_cancel(request, pk):
    item = get_object_or_404(Reservation, pk=pk)
    if item.user != request.user:
        raise PermissionDenied("Доступ запрещён. Чужая бронь")
    item.confirmed = False
    item.save()
    return redirect("reservation_list")
