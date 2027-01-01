"""RunDows shared operation state: queue, results, redacted diagnostics."""
from rundows.operations.center import OperationCenter, redact, state_label

def test_queue_and_results():
    center=OperationCenter()
    a=center.add("install","A")
    b=center.add("upgrade","B")
    assert [x.state for x in center.items]==["queued","queued"]
    assert center.update(a,state="running",stage="Downloading",percent=25)
    assert center.update(a,state="success",percent=100,exit_code=0)
    assert center.update(b,state="cancelled",stage="Stopped")
    assert not center.update(a,state="running")
    assert [x.state for x in center.items]==["success","cancelled"]
    assert "Çıkış kodu: 0" in center.details(a)

def test_diagnostics_redact_sensitive_values():
    c=OperationCenter()
    task=c.add("install","install")
    c.log(task,"Authorization: Bearer abc123 password=secret token:1234 api_key=abcd")
    log=c.details(task)
    for secret in ("abc123","secret","1234","abcd"):
        assert secret not in log
    assert "REDACTED" in log
    assert "Bearer [REDACTED]" in redact("Bearer abc123")

def test_bounded_history_and_logs():
    c=OperationCenter(max_history=2,max_log_lines=2)
    one=c.add("install","one")
    c.update(one,state="success")
    c.add("upgrade","two")
    last=c.add("driver","three")
    assert [x.name for x in c.items]==["two","three"]
    for line in ("one","two","three"):
        c.log(last,line)
    assert c.get(last).logs==["two","three"]

def test_percent_bounded_and_unknown_id_ignored():
    c=OperationCenter()
    task=c.add("install","test")
    assert not c.update(999,state="success")
    c.update(task,percent=200)
    assert c.get(task).percent==100
    c.update(task,percent=-10)
    assert c.get(task).percent==0

def test_exit_code_from_existing_worker_log():
    c=OperationCenter()
    task=c.add("upgrade","Package")
    c.log(task,"Başarısız: package (kod 1603)")
    assert c.get(task).exit_code==1603
    assert "Çıkış kodu: 1603" in c.details(task)

def test_diagnostic_line_is_bounded():
    c=OperationCenter()
    task=c.add("install","long output")
    c.log(task,"x"*100000)
    assert len(c.get(task).logs[0])==4000

def test_operation_status_labels_in_both_languages():
    assert state_label("queued")=="Sırada"
    assert state_label("running")=="Devam ediyor"
    assert state_label("success")=="Başarılı"
    assert state_label("failed","en")=="Failed"
    assert state_label("cancelled","en")=="Cancelled"

def test_uninstaller_launch_not_misreported_as_success():
    c=OperationCenter()
    task=c.add("uninstall","App")
    assert c.update(task,state="running")
    assert c.update(task,state="launched")
    assert state_label(c.get(task).state)=="Harici işlem başlatıldı"
    assert not c.update(task,state="success")

def test_cancellation_request_is_not_a_finished_result():
    c=OperationCenter()
    task=c.add("install","App")
    assert not c.update(task,state="cancelling")
    assert c.update(task,state="running")
    assert c.update(task,state="cancelling")
    assert state_label(c.get(task).state)=="İptal isteniyor"
    assert state_label(c.get(task).state,"en")=="Cancellation requested"
    assert c.update(task,state="cancelled")
    assert not c.update(task,state="running")

def test_request_cancellation_can_still_end_in_failure():
    c=OperationCenter()
    task=c.add("upgrade","App")
    c.update(task,state="running")
    c.update(task,state="cancelling")
    assert c.update(task,state="failed")
    assert c.get(task).state=="failed"
