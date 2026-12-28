import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { environment } from '../../../../environments/environment';
import { SubjectsService } from './subjects.service';

describe('SubjectsService', () => {
  const base = `${environment.apiBaseUrl}/subjects`;
  let service: SubjectsService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    service = TestBed.inject(SubjectsService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  const input = { name: 'DBMS', is_weak_subject: true, exam_date: '2027-01-15' };

  it('lists subjects', () => {
    service.list().subscribe();
    expect(http.expectOne(base).request.method).toBe('GET');
  });

  it('creates a subject with POST', () => {
    service.create(input).subscribe();
    const req = http.expectOne(base);
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual(input);
  });

  it('updates a subject with PATCH', () => {
    service.update('abc', input).subscribe();
    const req = http.expectOne(`${base}/abc`);
    expect(req.request.method).toBe('PATCH');
    expect(req.request.body).toEqual(input);
  });

  it('asks for the delete preview, then deletes', () => {
    service.deletePreview('abc').subscribe();
    expect(http.expectOne(`${base}/abc/delete-preview`).request.method).toBe('GET');
    service.delete('abc').subscribe();
    expect(http.expectOne(`${base}/abc`).request.method).toBe('DELETE');
  });
});
